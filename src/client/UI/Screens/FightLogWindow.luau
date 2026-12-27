--!strict
-- Fight log window (S134f, DESIGN §17): the last fights of this session (boss, Elite II, Invasion; newest first) on
-- the left, the full table of the picked one on the right: target and outcome, the header line (time, deaths, dodged
-- blows), the party's table (all columns) and the party's loot of a boss. Only the own party is ever shown.
-- walka-C (audit walka-liczby P8, SPOJNE 10): every fight (ordinary monsters too); the detail has two tabs, "Table"
-- and "Last hits" (the blows the player took in it, the data of the death card: who, how much, health left, seconds
-- before the end). A narrow window (a phone) picks the fight in a list folded at the top instead of the 190 px column.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local FightLoot = require(script.Parent.Parent.Components.FightLoot)
local FightTable = require(script.Parent.Parent.Components.FightTable)
local FightView = require(script.Parent.Parent.FightView)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Select = require(script.Parent.Parent.Components.Select)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Scale = require(script.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Recent: Fusion.Value<{ FightView.Summary }>,
	Selected: Fusion.Value<number>,
}

local LIST_WIDTH = 190
local ROW = 52
local HIT_ROW = 40 -- walka-C

-- walka-C: who dealt a blow: a monster's name key, a player's name, or the damage over time.
local function whoOf(use: Fusion.Use, hit: FightView.Hit): string
	if hit.who then
		return if Locale.has(hit.who) then Text.get(use, hit.who) else hit.who
	end
	if hit.dot and Locale.has(`fight.hits.dot.{hit.dot}`) then
		return Text.get(use, `fight.hits.dot.{hit.dot}`)
	end
	return Text.get(use, "fight.hits.unknown")
end

-- walka-C: the "Last hits" tab: the newest blow first.
local function hitsList(s: Scope, use: Fusion.Use, hits: { FightView.Hit }, order: number): Instance
	local rows: { Instance } = {
		s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
	}
	if #hits == 0 then
		table.insert(
			rows,
			s:New("TextLabel")({
				Size = UDim2.new(1, 0, 0, 40),
				BackgroundTransparency = 1,
				Text = Text.get(use, "fight.hits.none"),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		)
	end
	for i = #hits, 1, -1 do
		local hit = hits[i]
		local ago = (string.gsub(string.format("%.1f", hit.ago), "%.", Text.get(use, "format.decimal")))
		table.insert(
			rows,
			s:New("Frame")({
				LayoutOrder = #hits - i + 1,
				Size = UDim2.new(1, 0, 0, HIT_ROW),
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Small),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					s:New("TextLabel")({
						Size = UDim2.fromScale(0.6, 0.55),
						BackgroundTransparency = 1,
						Text = Text.get(
							use,
							"fight.hits.row",
							{ who = whoOf(use, hit), amount = Format.number(hit.amount) }
						),
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					s:New("TextLabel")({
						Position = UDim2.fromScale(0, 0.55),
						Size = UDim2.fromScale(0.6, 0.45),
						BackgroundTransparency = 1,
						Text = Text.get(use, "fight.hits.hp", { hp = Format.number(hit.hp) }),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = if hit.hp <= 0 then Theme.Paper.Warning else Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					s:New("TextLabel")({
						Position = UDim2.fromScale(0.6, 0),
						Size = UDim2.fromScale(0.4, 1),
						BackgroundTransparency = 1,
						Text = Text.get(use, "fight.hits.ago", { s = ago }),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
				},
			})
		)
	end
	return s:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = rows,
	})
end

local function FightLogWindow(scope: Scope, props: Props): Fusion.Child
	local compact = Fusion.peek(Scale.VirtualSize).X < 900
	local tab = scope:Value("table") -- walka-C: "table" | "hits"
	local listWidth = if compact then 0 else LIST_WIDTH
	local top = if compact then 52 else 0 -- walka-C: the folded fight list over the detail

	local list = scope:Computed(function(use, s: Scope): { Instance }
		local recent = use(props.Recent)
		local out: { Instance } = {}
		for i, summary in recent do
			local picked = s:Computed(function(use2): boolean
				return use2(props.Selected) == i
			end)
			table.insert(
				out,
				s:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, ROW),
					AutoButtonColor = false,
					BackgroundColor3 = s:Computed(function(use2): Color3
						return if use2(picked) then Theme.Paper.Hover else Theme.Paper.Raised
					end),
					Text = s:Computed(function(use2): string
						local outcome = Text.get(use2, `fight.outcome.{summary.outcome}`)
						return `{FightView.title(use2, summary)}\n{outcome}`
					end),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = s:Computed(function(use2): Color3
						return if use2(picked) then Theme.Paper.Heading else Theme.Paper.Text
					end),
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						props.Selected:set(i)
					end,
					[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
				})
			)
		end
		return out
	end)

	local empty = scope:Computed(function(use): boolean
		return #use(props.Recent) == 0
	end)
	local detail = scope:Computed(function(use, s: Scope): { Instance }
		local recent = use(props.Recent)
		local summary = recent[use(props.Selected)] or recent[1]
		if not summary then
			return {}
		end
		local outcome = Text.get(use, "fight.outcome." .. summary.outcome)
		local showHits = use(tab) == "hits"
		local items: { Instance } = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			s:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = Text.get(use, "fight.card.title", { name = FightView.title(use, summary) }),
				TextWrapped = true,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			s:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = `{outcome} · {FightView.headerLine(use, summary.header)}`,
				TextWrapped = true,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = if summary.outcome == "win" then Theme.Paper.Success else Theme.Paper.Warning,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			Tabs(s, {
				Tabs = {
					{ id = "table", label = Text.T(s, "fight.tab.table") },
					{ id = "hits", label = Text.T(s, "fight.tab.hits") },
				},
				Selected = tab,
				LayoutOrder = 3,
			}),
			if showHits
				then hitsList(s, use, summary.hits, 4)
				else FightTable(s, { Rows = summary.rows, Compact = compact, LayoutOrder = 4 }),
		}
		local drop = summary.drop
		if drop and not showHits then
			local loot = FightLoot(s, { Drop = drop, LayoutOrder = 5 })
			if loot then
				table.insert(items, loot)
			end
		end
		return items
	end)

	-- walka-C: a narrow window picks the fight from a folded list at the top
	local picked = scope:Value(tostring(Fusion.peek(props.Selected)) :: string?)
	table.insert(
		scope,
		scope:Observer(props.Selected):onChange(function()
			picked:set(tostring(Fusion.peek(props.Selected)))
		end)
	)
	local options = scope:Computed(function(use): { Select.Option }
		local out: { Select.Option } = {}
		for i, summary in use(props.Recent) do
			local outcome = Text.get(use, `fight.outcome.{summary.outcome}`)
			table.insert(out, { value = tostring(i), label = `{FightView.title(use, summary)} · {outcome}` })
		end
		return out
	end)
	local picker = if compact
		then scope:New("Frame")({
			Name = "Picker",
			Visible = scope:Computed(function(use): boolean
				return not use(empty)
			end),
			Size = UDim2.new(1, 0, 0, top),
			BackgroundTransparency = 1,
			ZIndex = 5,
			[Children] = {
				Select(scope, {
					Options = options,
					Selected = picked,
					Placeholder = Text.T(scope, "fight.recent"),
					OnChange = function(value: string)
						local index = tonumber(value)
						if index then
							props.Selected:set(index)
						end
					end,
				}),
			},
		})
		else nil

	return {
		picker :: any,
		-- no fight yet: one line in the middle of the whole window
		scope:New("TextLabel")({
			Name = "Empty",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Visible = empty,
			Text = Text.T(scope, "fight.recent.none"),
			TextWrapped = true,
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.TextMuted,
		}),
		scope:New("ScrollingFrame")({
			Name = "Recent",
			Visible = not compact,
			Size = UDim2.new(0, LIST_WIDTH, 1, 0),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 6),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				list :: any,
			},
		}),
		scope:New("ScrollingFrame")({
			Name = "Detail",
			Position = UDim2.fromOffset(if compact then 0 else listWidth + 12, top),
			Size = UDim2.new(1, if compact then 0 else -(listWidth + 12), 1, -top),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 8),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				detail :: any,
			},
		}),
	}
end

return FightLogWindow
