--!strict
-- Opening a Dragon Shop chest (Controllers' full view, UI/Notify.details): the chest, its lid thrown open, then the one
-- thing that came out with its name and what it is. No reel and no near misses: the result is already granted when this
-- opens, a tap beside it or OK closes it at any moment.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Components.Button)
local ChestFigure = require(script.Parent.Components.ChestFigure)
local ChestLogic = require(ReplicatedStorage.Shared.Logic.Chests)
local ChestOutcome = require(script.Parent.ChestOutcome)
local Chests = require(ReplicatedStorage.Shared.Data.Chests)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Notify)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Sounds)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local ChestReveal = {}

local WIDTH = 460
local FIGURE = 210
local FIGURE_PHONE = 110
local ICON = 88
local WAIT = 0.45 -- s the chest stands closed
local SHOW = 0.55 -- s from the lid's start until the thing appears

local function view(
	scope: Scope,
	chest: Chests.Chest,
	outcome: ChestLogic.Outcome,
	sheet: boolean,
	close: () -> (),
	openWardrobe: (start: { kind: string?, try: string? }?) -> ()
): Instance
	local color = Rarities.get(outcome.tier).nightColor
	local open = scope:Value(0)
	local shown = scope:Value(0)
	local lid = scope:Spring(open, 14, 0.55)
	local pop = scope:Spring(shown, 16, 0.6)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		task.wait(WAIT)
		if not alive then
			return
		end
		Sounds.play("open")
		open:set(1)
		task.wait(SHOW)
		if not alive then
			return
		end
		Sounds.play(if outcome.tier >= Rarities.LEGENDARY then "legendary" else "success")
		shown:set(1)
	end)
	local hidden = scope:Computed(function(use): number
		return math.clamp(1 - use(pop), 0, 1)
	end)
	local def = if outcome.kind == "cosmetic" then Cosmetics.get(outcome.id) else nil

	local function line(
		order: number,
		height: number,
		text: Fusion.UsedAs<string>,
		size: number,
		tint: Color3
	): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, height),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = if order == 3 then Theme.Fonts.Display else Theme.Fonts.Body,
			TextSize = size,
			TextColor3 = tint,
			TextTransparency = hidden,
			TextTruncate = Enum.TextTruncate.AtEnd,
		})
	end

	return scope:New("Frame")({
		Name = "ChestReveal",
		AnchorPoint = if sheet then Vector2.zero else Vector2.new(0.5, 0.5),
		Position = if sheet then UDim2.new() else UDim2.fromScale(0.5, 0.5),
		Size = if sheet then UDim2.fromScale(1, 0) else UDim2.fromOffset(WIDTH, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Surface,
		Active = true, -- a tap inside never reaches the veil
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Large }),
			scope:New("UIStroke")({
				Thickness = Theme.Stroke.Thick,
				Color = scope:Computed(function(use): Color3
					return Theme.Brass.Frame:Lerp(color, math.clamp(use(pop), 0, 1))
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Padding.Medium),
				PaddingBottom = UDim.new(0, Theme.Padding.Large),
				PaddingLeft = UDim.new(0, Theme.Padding.Large),
				PaddingRight = UDim.new(0, Theme.Padding.Large),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			ChestFigure(scope, {
				Chest = chest,
				Open = lid,
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, if sheet then FIGURE_PHONE else FIGURE),
			}),
			scope:New("Frame")({
				Name = "Prize",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, ICON),
				BackgroundTransparency = 1,
				[Children] = scope:New("Frame")({
					Name = "Icon",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromOffset(ICON, ICON),
					BackgroundColor3 = Theme.Paper.Sunken,
					[Children] = {
						scope:New("UIScale")({
							Scale = scope:Computed(function(use): number
								return math.max(0, use(pop))
							end),
						}),
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
						scope:New("UIStroke")({ Color = color, Thickness = Theme.Stroke.Thick }),
						ChestOutcome.icon(scope, outcome, ICON - 12),
					},
				}),
			}),
			line(3, 34, ChestOutcome.name(scope, outcome), Theme.TextSize.Large, color),
			line(4, 22, ChestOutcome.kindText(scope, outcome), Theme.TextSize.Small, Theme.Paper.TextMuted),
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 5,
				Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(shown) == 1
				end),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Medium),
					}),
					(if def
						then Button(scope, {
							LayoutOrder = 1,
							Text = Text.T(scope, "premium.chest.toWardrobe"),
							Variant = "primary",
							Size = UDim2.fromOffset(190, Theme.Size.ButtonHeight),
							OnClick = function()
								close()
								openWardrobe({ kind = def.kind :: string, try = def.id })
							end,
						})
						else nil) :: any,
					Button(scope, {
						LayoutOrder = 2,
						Text = Text.T(scope, "reveal.ok"),
						Variant = if def then "secondary" else "primary",
						Size = UDim2.fromOffset(150, Theme.Size.ButtonHeight),
						OnClick = close,
					}),
				},
			}),
		} :: any,
	})
end

function ChestReveal.show(
	chest: Chests.Chest,
	outcome: ChestLogic.Outcome,
	openWardrobe: (start: { kind: string?, try: string? }?) -> ()
)
	Notify.details(function(scope: Scope, close: () -> (), sheet: boolean): Instance
		return view(scope, chest, outcome, sheet, close, openWardrobe)
	end)
end

return ChestReveal
