--!strict
-- Resource bar (HP / Mana / Energy / EXP) with a spring-animated fill and an optional "cur / max" label.
-- W28: `Ghost` leaves a pale brass segment where a loss was, which holds briefly and drains to the new value
-- (several hits in a row add up first); `Pulse` makes the fill breathe (the player's HP when it is low).
-- R02 F0b-2 (family A): the ghost holds Theme.Anim.BarGhostHold (0.6 s); `Shield` (an absorb, same units as Value)
-- draws a pale blue segment after the fill, `Heal` (an incoming heal) a translucent green one after that, both clamped
-- to the bar; `Under` (the HUD portrait without a panel, owner 2026-12-27): the bar's first px lie under the portrait,
-- so its 0..100 % runs over the rest, and it stands on the open sky: a dark contour, a deep fill with a bright end,
-- outlined numbers; `Pill` writes the numbers on a small dark pill in the middle (readable on any fill, 13 px).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children
local peek = Fusion.peek

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Value: UsedAs<number>,
	Max: UsedAs<number>,
	Color: UsedAs<Color3>,
	Label: UsedAs<string>?, -- prefix, e.g. "HP"
	ShowNumbers: boolean?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	Name: string?,
	Surface: Theme.SurfaceName?, -- S135: the bar always draws its dark track; kept so callers can say where it stands
	Ghost: boolean?, -- W28: trailing segment of a loss (a bar whose owner never changes: the player's own HP)
	Pulse: Fusion.StateObject<boolean>?, -- W28: the fill breathes while true
	Shield: UsedAs<number>?, -- R02: absorb amount after the fill
	Heal: UsedAs<number>?, -- R02: incoming heal after the fill and the shield
	Pill: boolean?, -- R02: the numbers on a dark pill
	Under: number?, -- px of the bar hidden at its left (Hud/Portrait); also the look without a panel
}

local GHOST_MIX = 0.55 -- how far the ghost goes from the bar colour towards bright brass
-- The "cur / max" numbers need a bar at least this tall: a thinner strip (guild level, goals, achievements) clipped
-- them, and its caller already writes them beside it. `ShowNumbers = true` still forces them.
local NUMBERS_MIN = Theme.TextSize.Small + 2
local OUTLINE = 1.5 -- the numbers' dark outline on a bar without a panel (`Under`)
local PULSE_PEAK = 0.72 -- transparency of the light veil over the fill at the top of a breath

local function Bar(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local ratio = scope:Computed(function(use): number
		local max: number = use(props.Max)
		if max <= 0 then
			return 0
		end
		local value: number = use(props.Value)
		return math.clamp(value / max, 0, 1)
	end)
	local animated = scope:Spring(ratio, Theme.Anim.BarSpeed, 1)
	local under = props.Under or 0
	local open = props.Under ~= nil
	-- a share of the visible part as a width, and a point of it as a position
	local function along(r: number): UDim
		return UDim.new(r, under * (1 - r))
	end
	local corner = if open then UDim.new(0, 1) else Theme.Corner.Small

	-- R02: a share of the bar for an extra amount (shield, heal), clamped to what is left after `from`
	local function share(amount: UsedAs<number>?): Fusion.Computed<number>
		return scope:Computed(function(use): number
			local max: number = use(props.Max)
			if amount == nil or max <= 0 then
				return 0
			end
			local value: number = use(amount)
			return math.clamp(value / max, 0, 1)
		end)
	end
	local shield = share(props.Shield)
	local heal = share(props.Heal)
	local function segment(
		name: string,
		color: Color3,
		transparency: number,
		at: (Fusion.Use) -> number,
		width: (Fusion.Use) -> number
	): Instance
		return scope:New("Frame")({
			Name = name,
			BackgroundColor3 = color,
			BackgroundTransparency = transparency,
			BorderSizePixel = 0,
			Position = scope:Computed(function(use): UDim2
				return UDim2.new(along(math.clamp(at(use), 0, 1)), UDim.new(0, 0))
			end),
			Size = scope:Computed(function(use): UDim2
				local start = math.clamp(at(use), 0, 1)
				local w = math.clamp(width(use), 0, 1 - start)
				return UDim2.new(w, -under * w, 1, 0)
			end),
			Visible = scope:Computed(function(use): boolean
				return width(use) > 0
			end),
			ZIndex = 2,
		})
	end
	local extras: { Instance } = {}
	if props.Shield ~= nil then
		table.insert(
			extras,
			segment("Shield", Theme.Resource.Shield, 0.2, function(use)
				return use(animated)
			end, function(use)
				return use(shield)
			end)
		)
	end
	if props.Heal ~= nil then
		table.insert(
			extras,
			segment("Heal", Theme.Resource.Heal, 0.55, function(use)
				return use(animated) + use(shield)
			end, function(use)
				return use(heal)
			end)
		)
	end

	-- W28: the ghost of a loss. A drop starts (or restarts) the hold; when it ends the ghost drains to the value.
	-- A gain hides the ghost at once.
	local ghost: Instance? = nil
	if props.Ghost then
		local alive = true
		table.insert(scope, function()
			alive = false
		end)
		local goal = scope:Value(peek(ratio))
		local draining = scope:Value(false)
		local shown = scope:Tween(goal, Theme.Anim.BarGhost)
		local token = 0
		scope:Observer(ratio):onChange(function()
			local now = peek(ratio)
			token += 1
			if now >= peek(goal) then
				draining:set(false)
				goal:set(now)
				return
			end
			draining:set(true)
			local mine = token
			task.delay(Theme.Anim.BarGhostHold, function()
				if alive and mine == token then
					goal:set(peek(ratio))
				end
			end)
		end)
		ghost = scope:New("Frame")({
			Name = "Ghost",
			BackgroundColor3 = scope:Computed(function(use): Color3
				return Theme.mix(use(props.Color), Theme.Brass.Bright, GHOST_MIX)
			end),
			Visible = draining,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(along(math.clamp(use(shown), 0, 1)), UDim.new(1, 0))
			end),
			ZIndex = 1,
			[Children] = scope:New("UICorner")({ CornerRadius = corner }),
		})
	end

	-- W28: a light veil over the fill that breathes in and out while `Pulse` is true (an engine tween, no per-frame work)
	local veil: Instance? = nil
	local pulse = props.Pulse
	if pulse then
		local frame = scope:New("Frame")({
			Name = "Pulse",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Plain,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			[Children] = scope:New("UICorner")({ CornerRadius = corner }),
		}) :: Frame
		veil = frame
		local tween: Tween? = nil
		table.insert(scope, function()
			if tween then
				tween:Cancel()
			end
		end)
		scope:Observer(pulse):onBind(function()
			if tween then
				tween:Cancel()
				tween = nil
			end
			frame.BackgroundTransparency = 1
			if peek(pulse) then
				local breath = TweenService:Create(frame, Theme.Anim.BarPulse, { BackgroundTransparency = PULSE_PEAK })
				breath:Play()
				tween = breath
			end
		end)
	end

	local labelText = scope:Computed(function(use): string
		local label = use(props.Label)
		local size: UDim2? = use(props.Size)
		local least = if props.Pill then Theme.TextSize.Tiny + 2 else NUMBERS_MIN
		local roomy = size == nil or size.Y.Scale > 0 or size.Y.Offset >= least
		if props.ShowNumbers == false or (props.ShowNumbers == nil and not roomy) then
			return label or ""
		end
		local numbers = `{Format.number(use(props.Value))} / {Format.number(use(props.Max))}`
		return if label then `{label}  {numbers}` else numbers
	end)

	return scope:New("Frame")({
		Name = props.Name or "Bar",
		Size = props.Size or UDim2.new(1, 0, 0, Theme.Size.BarHeight),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		BackgroundColor3 = if open then Theme.Iron.Surface else Theme.Resource.Track,
		ClipsDescendants = true,

		[Children] = {
			scope:New("UICorner")({ CornerRadius = corner }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if open then Theme.Resource.Track else Theme.Brass.Line,
				Thickness = if open then Theme.Stroke.Normal else Theme.Stroke.Thin,
			}),
			ghost :: any,
			scope:New("Frame")({
				Name = "Fill",
				BackgroundColor3 = props.Color,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(along(math.clamp(use(animated), 0, 1)), UDim.new(1, 0))
				end),
				ZIndex = 2,
				[Children] = {
					veil :: any,
					scope:New("UICorner")({ CornerRadius = corner }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = if open
							then ColorSequence.new({
								ColorSequenceKeypoint.new(0, Theme.Plain),
								ColorSequenceKeypoint.new(0.3, Theme.mix(Theme.Plain, Theme.Shade, 0.06)),
								ColorSequenceKeypoint.new(0.6, Theme.mix(Theme.Plain, Theme.Shade, 0.12)),
								ColorSequenceKeypoint.new(1, Theme.mix(Theme.Plain, Theme.Shade, 0.5)),
							})
							else ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.3)),
					}),
					-- the bright end of a fill that is not full
					if open
						then scope:New("Frame")({
							Name = "End",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.new(0, 2, 1, 0),
							BackgroundColor3 = Theme.Plain,
							BackgroundTransparency = 0.2,
							BorderSizePixel = 0,
							Visible = scope:Computed(function(use): boolean
								return use(ratio) < 1
							end),
							ZIndex = 2,
						})
						else nil :: any,
				},
			}),
			extras :: any,
			-- the light along the top edge
			if open
				then scope:New("Frame")({
					Name = "Shine",
					Size = UDim2.new(1, 0, 0, 1),
					BackgroundColor3 = Theme.Plain,
					BackgroundTransparency = 0.6,
					BorderSizePixel = 0,
					ZIndex = 2,
				})
				else nil :: any,
			scope:New("TextLabel")({
				Name = "Label",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, under / 2, 0.5, 0),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = if props.Pill then 0.25 else 1,
				Size = if props.Pill
					then scope:Computed(function(use): UDim2
						local text = use(labelText)
						if text == "" then
							return UDim2.fromScale(0, 0)
						end
						local width = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
						return UDim2.new(0, width + 2 * Theme.Padding.Small, 1, -2)
					end)
					else UDim2.fromScale(1, 1),
				Text = labelText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = if props.Pill or open then Theme.TextSize.Tiny else Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = if open then 1 else 0.3,
				ZIndex = 3,
				[Children] = if open
					then scope:New("UIStroke")({ Thickness = OUTLINE, Color = Theme.Resource.Track })
					elseif props.Pill then scope:New("UICorner")({ CornerRadius = Theme.Corner.Round })
					else nil,
			}),
		},
	})
end

return Bar
