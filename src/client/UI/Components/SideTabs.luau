--!strict
-- Vertical tab list (S23, dev panel): one button per tab in a scrolling column; the selected tab is
-- highlighted with a brass bar. Rows are 44 px high (touch). S135: roles of its `Surface`.
-- UI plan 2026-11-10 (package C): a row is Theme.Size.TabHeight, its label one line ('…' at its end); the column
-- scrolls when the rows do not fit.
-- Owner 2026-12-09 (the wooden board, UI/Wood): stone rows like the tabs on top, the chosen one lighter with white
-- text and a brass bar at its left end.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

export type Tab = { id: string, label: Fusion.UsedAs<string> }

export type Props = {
	Tabs: { Tab },
	Selected: Fusion.Value<string>,
	Size: Fusion.UsedAs<UDim2>?,
	Position: Fusion.UsedAs<UDim2>?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
}

-- Room around the rows for their edge (a scrolling frame clips what stands past its sides).
local EDGE = Theme.Stroke.Normal

local function SideTabs(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local rows = {}
	for i, tab in props.Tabs do
		local selected = scope:Computed(function(use): boolean
			return use(props.Selected) == tab.id
		end)
		local hovered = scope:Value(false)
		table.insert(
			rows,
			scope:New("TextButton")({
				Name = tab.id,
				LayoutOrder = i,
				Size = UDim2.new(1, 0, 0, Theme.Size.TabHeight),
				AutoButtonColor = false,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return Wood.stoneFace(use(selected), use(hovered))
				end),
				Text = tab.label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(selected) then Theme.Stone.Text else Theme.Stone.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextWrapped = false,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					if Fusion.peek(props.Selected) ~= tab.id then
						Sounds.play("click")
						props.Selected:set(tab.id)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 14),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Stone.Edge,
					}),
					Wood.stoneLight(scope),
					Wood.bevel(scope),
					scope:New("Frame")({
						Name = "Bar",
						Position = UDim2.fromOffset(-14, 6),
						Size = UDim2.new(0, 4, 1, -12),
						BackgroundColor3 = Theme.Brass.Bright,
						BorderSizePixel = 0,
						Visible = selected,
					}),
				},
			})
		)
	end
	return scope:New("ScrollingFrame")({
		Name = "SideTabs",
		Size = props.Size or UDim2.new(0, 170, 1, 0),
		Position = props.Position,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 4,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			-- the rows' edges stay inside the scrolling frame, which would cut them at its sides (2026-12-09)
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, EDGE),
				PaddingBottom = UDim.new(0, EDGE),
				PaddingLeft = UDim.new(0, EDGE),
				PaddingRight = UDim.new(0, EDGE),
			}),
			rows :: any,
		},
	})
end

return SideTabs
