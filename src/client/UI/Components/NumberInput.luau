--!strict
-- Number field (S23): [−] [box] [+], clamped to Min..Max, whole numbers by default (Step 1). Typing a value
-- and leaving the box (or Enter) applies it; invalid text snaps back. 44 px high (touch).
-- HUD R02 kontrolki (P5, family A): the step buttons are stone tiles of the row's height (no Roblox auto colour: hover
-- lights the rim amber), "−" is dimmed and takes no click at Min, "+" at Max, every step clicks (Sounds); `ShowMax`
-- adds a "Max" tile that sets Max at once (selling and trading stacks). The box is a sunken strip with the value in
-- bold; its rim turns amber while typing. `Disabled` dims it all and takes no input.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

export type Props = {
	Value: Fusion.Value<number>,
	Min: number?,
	Max: number?,
	Step: number?,
	Integer: boolean?, -- default true
	Size: Fusion.UsedAs<UDim2>?,
	LayoutOrder: number?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
	ShowMax: boolean?, -- R02: a "Max" tile after "+" (needs a finite Max)
	Disabled: Fusion.UsedAs<boolean>?, -- R02: dimmed, no input
}

local STEP_W = Theme.Size.MinTouch - 6
local MAX_W = 56
local GAP = 4
local DISABLED_ALPHA = 0.55

local function NumberInput(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local min = props.Min or -math.huge
	local max = props.Max or math.huge
	local step = props.Step or 1
	local integer = props.Integer ~= false
	local roles = Theme.surface(props.Surface)
	local showMax = props.ShowMax == true and max < math.huge
	local off = scope:Computed(function(use): boolean
		return props.Disabled ~= nil and use(props.Disabled) == true
	end)
	local focused = scope:Value(false)

	local function clamp(n: number): number
		if integer then
			n = math.floor(n + 0.5)
		end
		return math.clamp(n, min, max)
	end

	local typed = scope:Value(tostring(Fusion.peek(props.Value)))
	scope:Observer(props.Value):onChange(function()
		typed:set(tostring(Fusion.peek(props.Value)))
	end)

	local function apply(text: string)
		local n = tonumber(text)
		if n == nil or n ~= n or Fusion.peek(off) then
			typed:set(tostring(Fusion.peek(props.Value)))
			return
		end
		local value = clamp(n)
		props.Value:set(value)
		typed:set(tostring(value))
	end

	-- a stone tile; `blocked(use)` dims it and stops its click (the bound it would pass)
	local function tile(
		text: Fusion.UsedAs<string>,
		width: number,
		order: number,
		textSize: number,
		blocked: (Fusion.Use) -> boolean,
		act: () -> ()
	): Instance
		local hovered = scope:Value(false)
		local dead = scope:Computed(function(use): boolean
			return use(off) or blocked(use)
		end)
		local fade = scope:Computed(function(use): number
			return if use(dead) then DISABLED_ALPHA else 0
		end)
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.new(0, width, 1, 0),
			AutoButtonColor = false,
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(hovered) and not use(dead) then Theme.Stone.Hover else Theme.Stone.Top
			end),
			BackgroundTransparency = fade,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = textSize,
			TextColor3 = Theme.Stone.Text,
			TextTransparency = fade,
			[OnEvent("MouseEnter")] = function()
				hovered:set(true)
			end,
			[OnEvent("MouseLeave")] = function()
				hovered:set(false)
			end,
			[OnEvent("Activated")] = function()
				if Fusion.peek(dead) then
					return
				end
				Sounds.play("click")
				act()
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = scope:Computed(function(use): Color3
						return if use(hovered) and not use(dead) then Theme.Accent.Top else Theme.Brass.Dark
					end),
					Transparency = fade,
				}),
			},
		})
	end

	local room = 2 * STEP_W + 2 * GAP + (if showMax then MAX_W + GAP else 0)

	return scope:New("Frame")({
		Name = "NumberInput",
		LayoutOrder = props.LayoutOrder,
		Size = props.Size or UDim2.fromOffset(170 + (if showMax then MAX_W + GAP else 0), Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
				VerticalAlignment = Enum.VerticalAlignment.Center,
			}),
			tile("−", STEP_W, 1, Theme.TextSize.Large, function(use)
				return use(props.Value) <= min
			end, function()
				props.Value:set(clamp(Fusion.peek(props.Value) - step))
			end),
			scope:New("TextBox")({
				LayoutOrder = 2,
				Size = UDim2.new(1, -room, 1, 0),
				BackgroundColor3 = roles.Sunken,
				ClearTextOnFocus = false,
				TextEditable = scope:Computed(function(use): boolean
					return not use(off)
				end),
				Text = typed,
				[Out("Text")] = typed,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = roles.Text,
				TextTransparency = scope:Computed(function(use): number
					return if use(off) then DISABLED_ALPHA else 0
				end),
				[OnEvent("Focused")] = function()
					focused:set(true)
				end,
				[OnEvent("FocusLost")] = function()
					focused:set(false)
					apply(Fusion.peek(typed))
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = scope:Computed(function(use): Color3
							return if use(focused) then Theme.Accent.Top else roles.Border
						end),
					}),
				},
			}),
			tile("+", STEP_W, 3, Theme.TextSize.Large, function(use)
				return use(props.Value) >= max
			end, function()
				props.Value:set(clamp(Fusion.peek(props.Value) + step))
			end),
			if showMax
				then tile(Text.T(scope, "ui.number.max"), MAX_W, 4, Theme.TextSize.Small, function(use)
					return use(props.Value) >= max
				end, function()
					props.Value:set(clamp(max))
				end) :: any
				else nil,
		},
	})
end

return NumberInput
