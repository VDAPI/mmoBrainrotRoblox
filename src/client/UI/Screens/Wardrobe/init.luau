--!strict
-- The wardrobe (S35; the window of mock-up R03, docs/zespol/postac/OKNO.md). One scene: the character on its dais on the
-- left, the shelf of clear tiles with the card of the picked thing on the right, the departments as tabs in the wood
-- over the board (a phone: icons left of it). This file puts the parts together; Model knows and does everything:
--   Depts    the five departments (Cosmetics.groups)      Shelf   the kinds, the class filter, the tiles, the mounts
--   Preview  the figure, pet or mount in the view         Picked  the card: name, (i), lines, Buy / Put on / Take off
--   Sets     the five saved sets (Wardrobe+)              WardrobeTransmog  the looks of weapons (S154)
-- UI/WardrobeStart picks the first kind and the tried-on thing when another window opens the wardrobe. Every part
-- stands where Logic/GearLayout.wardrobe puts it in the window's own size (UI/ViewSize). It gives back Window.Parts:
-- the balance with "+" in the title bar, the scene without a padding, the window's own scale on a small PC screen
-- (Logic/WindowFrame.zoom).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Depts = require(script.Depts)
local Device = require(script.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Model = require(script.Model)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Picked = require(script.Picked)
local Preview = require(script.Preview)
local Scale = require(script.Parent.Parent.Scale)
local Sets = require(script.Sets)
local Shelf = require(script.Shelf)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local ViewSize = require(script.Parent.Parent.ViewSize)
local WardrobeStart = require(script.Parent.Parent.WardrobeStart)
local Window = require(script.Parent.Parent.Components.Window)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = Model.Props

-- Until the content is measured: the PC window under its title band.
local AREA_PC: GearLayout.Size = { w = WindowFrame.WARDROBE.w, h = WindowFrame.WARDROBE.h - WindowFrame.HEADER }
local PLATE_PAD = 10

local function Wardrobe(scope: Scope, props: Props?): Window.Parts
	local startKind = WardrobeStart.kind
	local startTry = if WardrobeStart.try then Cosmetics.get(WardrobeStart.try) else nil
	WardrobeStart.kind = nil
	WardrobeStart.try = nil
	local given: Props = props or {}
	local m = Model.new(scope, given, startKind, startTry)

	local view = ViewSize.new(scope)
	local compact = PhoneLayout.Compact
	local layout = scope:Computed(function(use): GearLayout.Wardrobe
		return GearLayout.wardrobe(use(view.size) or AREA_PC, use(Device.Touch), use(compact))
	end)
	local root = scope:New("Frame")({
		Name = "Wardrobe",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			Preview(scope, { Model = m, Layout = layout }),
			Depts(scope, { Model = m, Layout = layout }),
			Sets.row(scope, m, layout) :: any,
			Shelf(scope, { Model = m, Layout = layout }) :: any,
			Picked(scope, { Model = m, Layout = layout }),
		} :: any,
	})
	view.watch(root)

	-- the balance and the way to more of it (S120: the Dragon Shop on the currency tab)
	local balance = scope:Computed(function(use): string
		return Format.number(use(m.shards) or 0)
	end)
	local plate = scope:Computed(function(use): number
		return 16 + 4 + TextMeasure.width(use, use(balance), Theme.Fonts.BodyBold, Theme.TextSize.Small) + 2 * PLATE_PAD
	end)
	local tall = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.HEADER_COMPACT else GearLayout.TOUCH
	end)
	local openShop = given.OpenShop
	local corner = scope:New("Frame")({
		Name = "Balance",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(plate) + 6 + use(tall), use(tall))
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Plate",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(plate), 34)
				end),
				BackgroundColor3 = Theme.Paper.Sunken,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Thin }),
					CurrencyIcon(scope, {
						Currency = "dragon",
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(0, PLATE_PAD, 0.5, 0),
						Size = UDim2.fromOffset(16, 16),
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(PLATE_PAD + 20, 0),
						Size = UDim2.new(1, -(PLATE_PAD + 20), 1, 0),
						BackgroundTransparency = 1,
						Text = balance,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Link,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				},
			}),
			Button(scope, {
				Name = "TopUp",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.fromScale(1, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(tall), use(tall))
				end),
				Text = "+",
				Visible = openShop ~= nil,
				OnClick = function()
					if openShop then
						openShop()
					end
				end,
			}),
		},
	})

	return {
		Content = root,
		-- the phone's icons have no names: the title says which department is open
		Title = scope:Computed(function(use): string
			if not use(compact) then
				return Text.get(use, "window.wardrobe.title")
			end
			local name = if use(m.setsOpen) then "wardrobe.outfits" else `wardrobe.group.{use(m.group)}`
			return Text.get(use, "wardrobe.title.dept", { name = Text.get(use, name) })
		end),
		Corner = corner,
		CornerRoom = scope:Computed(function(use): number
			return use(plate) + 6 + use(tall) + Theme.Padding.Small
		end),
		Scene = {
			Band = scope:Computed(function(use): number
				return use(layout).band
			end),
			Rail = scope:Computed(function(use): number
				return use(layout).rail
			end),
		},
		Zoom = scope:Computed(function(use): number
			local screen = use(Scale.Viewport)
			return WindowFrame.zoom(screen.X, screen.Y, use(Scale.Value))
		end),
	}
end

return Wardrobe
