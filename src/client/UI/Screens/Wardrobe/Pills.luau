--!strict
-- A row of the wardrobe's small choices (mock-up R03): the kinds of a department, the outfit filter. The chosen one is
-- the board's lighter navy with the heading's gold and an amber line over it (as every tab, UI review 2); gold itself stays with the main button.
-- `Joined`: no gaps (the filter). A row wider than its room scrolls sideways, the chosen one in view.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Pill = { id: string, label: string }

export type Props = {
	Items: UsedAs<{ Pill }>,
	Selected: UsedAs<string>,
	OnPick: (id: string) -> (),
	Height: UsedAs<number>,
	Size: UsedAs<UDim2>,
	Position: UsedAs<UDim2>?,
	AnchorPoint: Vector2?,
	Joined: boolean?,
	Visible: UsedAs<boolean>?,
	Name: string,
}

local GAP = 4
local PAD = 12

local Pills = {}

-- The width of a pill, and of a whole row (the caller keeps that much room for a joined one).
local function widthOf(use: Fusion.Use, label: string, height: number): number
	return math.max(height, TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Small) + 2 * PAD)
end

function Pills.width(use: Fusion.Use, items: { Pill }, height: number, joined: boolean?): number
	local width = 0
	for i, item in items do
		width += widthOf(use, item.label, height) + (if i > 1 and not joined then GAP else 0)
	end
	return width
end

function Pills.new(scope: Scope, props: Props): Instance
	local gap = if props.Joined then 0 else GAP
	local row: ScrollingFrame
	row = scope:New("ScrollingFrame")({
		Name = props.Name,
		Size = props.Size,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Visible = props.Visible,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.X,
		ScrollingDirection = Enum.ScrollingDirection.X,
		ScrollBarThickness = 0,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, gap),
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				local out: { Instance } = {}
				for i, item in use(props.Items) do
					local chosen = s:Computed(function(use2): boolean
						return use2(props.Selected) == item.id
					end)
					local hovered = s:Value(false)
					table.insert(
						out,
						s:New("TextButton")({
							Name = item.id,
							LayoutOrder = i,
							Size = UDim2.new(0, widthOf(use, item.label, use(props.Height)), 1, 0),
							AutoButtonColor = false,
							BackgroundColor3 = s:Computed(function(use2): Color3
								return if use2(chosen)
									then Theme.Paper.Selected
									elseif use2(hovered) then Theme.Paper.Hover
									else Theme.Paper.Raised
							end),
							Text = item.label,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = s:Computed(function(use2): Color3
								return if use2(chosen) then Theme.Paper.Heading else Theme.Paper.TextMuted
							end),
							[OnEvent("MouseEnter")] = function()
								hovered:set(true)
							end,
							[OnEvent("MouseLeave")] = function()
								hovered:set(false)
							end,
							[OnEvent("Activated")] = function()
								Sounds.play("click")
								props.OnPick(item.id)
							end,
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								s:New("UIStroke")({
									ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
									Color = Theme.Paper.Rule,
									Thickness = Theme.Stroke.Thin,
								}),
								s:New("Frame")({
									Name = "Mark",
									AnchorPoint = Vector2.new(0.5, 0),
									Position = UDim2.fromScale(0.5, 0),
									Size = UDim2.new(1, -4, 0, 3),
									BackgroundColor3 = Theme.Accent.Top,
									BorderSizePixel = 0,
									Visible = chosen,
									[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
								}),
							},
						})
					)
				end
				return out
			end) :: any,
		},
	}) :: ScrollingFrame
	-- the chosen one in view (a department opened on its last kind from another window)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local function reveal()
		task.defer(function()
			local chosen = if alive then row:FindFirstChild(Fusion.peek(props.Selected)) else nil
			if not chosen or not chosen:IsA("GuiObject") then
				return
			end
			local left = chosen.AbsolutePosition.X - row.AbsolutePosition.X
			local right = left + chosen.AbsoluteSize.X - row.AbsoluteSize.X
			if left < 0 then
				row.CanvasPosition += Vector2.new(left, 0)
			elseif right > 0 then
				row.CanvasPosition += Vector2.new(right, 0)
			end
		end)
	end
	scope:Observer(props.Selected :: any):onBind(reveal)
	return row
end

return Pills
