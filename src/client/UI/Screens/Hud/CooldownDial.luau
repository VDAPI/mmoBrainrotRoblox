--!strict
-- HUD R02 (package `pasek`, audit hud.pasek P1): a cooldown as a clock dial over a slot (Hud/SkillBar) or a potion
-- flask (Hud/PotionBar): a dark wedge from a bright hand to 12 o'clock that the hand sweeps away clockwise.
-- Roblox has no conic fill, so the wedge is two half discs, each clipped to its half of the slot and turned
-- (Logic/SkillSlotState.dial). With the HUD effects sheet uploaded (UiArt.hudFx "clock_half", a white right half disc)
-- each half is that picture turned; until then each half is a square frame whose UIGradient (a hard step at 0.5) is
-- turned instead, which needs no picture. A round dial (a flask) has a circle for its square.
-- Fills its parent; draws nothing while the fraction is 0.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local SkillSlotState = require(ReplicatedStorage.Shared.Logic.SkillSlotState)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Fraction: Fusion.UsedAs<number>, -- 0..1 of the cooldown left
	Round: boolean?, -- a circle (a flask) instead of the slot's square
	Corner: UDim?, -- the square's corner (the slot's)
	Hand: boolean?, -- the bright hand at the wedge's edge
	ZIndex: number?,
	Color: Color3?, -- the wedge (default Theme.Shade)
	Alpha: number?, -- its transparency (default SkillSlotState.DIAL_ALPHA; Hud/PetRing: a solid ring)
}

-- A half disc's picture must cover the corners of a square slot: its diameter is the square's diagonal.
local SQUARE_COVER = 1.415
-- The gradient that keeps one half of a square: opaque on the low side, a hard step in the middle.
local HALF = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0),
	NumberSequenceKeypoint.new(0.5, 0),
	NumberSequenceKeypoint.new(0.501, 1),
	NumberSequenceKeypoint.new(1, 1),
})

local function CooldownDial(scope: Scope, props: Props): Instance
	local z = props.ZIndex or 3
	local color = props.Color or Theme.Shade
	local alpha = props.Alpha or SkillSlotState.DIAL_ALPHA
	local dial = scope:Computed(function(use): SkillSlotState.Dial
		return SkillSlotState.dial(use(props.Fraction))
	end)
	local art, region = UiArt.regionArt(UiArt.hudFx("clock_half"))
	local corner = if props.Round then UDim.new(0.5, 0) else (props.Corner or Theme.Corner.Small)

	-- One half of the dial: `right` = the half 0..180 clockwise from 12 o'clock.
	local function half(right: boolean): Instance
		local rotation = scope:Computed(function(use): number
			local d = use(dial)
			return if right then d.right else d.left
		end)
		local shown = scope:Computed(function(use): boolean
			local d = use(dial)
			return if right then d.rightShown else d.leftShown
		end)
		local piece: Instance
		if art and region then
			local cover = if props.Round then 1 else SQUARE_COVER
			piece = scope:New("ImageLabel")({
				Name = "Disc",
				AnchorPoint = Vector2.new(0.5, 0.5),
				-- the slot's centre: the left edge of the right half, the right edge of the left half
				Position = UDim2.fromScale(if right then 0 else 1, 0.5),
				Size = UDim2.fromScale(2 * cover, cover),
				BackgroundTransparency = 1,
				Image = art,
				ImageRectOffset = Vector2.new(region.x, region.y),
				ImageRectSize = Vector2.new(region.w, region.h),
				ImageColor3 = color,
				ImageTransparency = alpha,
				Rotation = rotation,
				ZIndex = z,
			})
		else
			-- a disc at rotation r covers r..r+180: the gradient's opaque low side faces away from its direction,
			-- which is r + 180 in Roblox's angles (0 = right, clockwise)
			piece = scope:New("Frame")({
				Name = "Square",
				Position = UDim2.fromScale(if right then -1 else 0, 0),
				Size = UDim2.fromScale(2, 1),
				BackgroundColor3 = color,
				BackgroundTransparency = alpha,
				BorderSizePixel = 0,
				ZIndex = z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = corner }),
					scope:New("UIGradient")({
						Transparency = HALF,
						Rotation = scope:Computed(function(use): number
							return use(rotation) + 180
						end),
					}),
				},
			})
		end
		return scope:New("Frame")({
			Name = if right then "Right" else "Left",
			Position = UDim2.fromScale(if right then 0.5 else 0, 0),
			Size = UDim2.fromScale(0.5, 1),
			BackgroundTransparency = 1,
			ClipsDescendants = true,
			Visible = shown,
			ZIndex = z,
			[Children] = piece,
		})
	end

	return scope:New("Frame")({
		Name = "Dial",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		ZIndex = z,
		Visible = scope:Computed(function(use): boolean
			return use(props.Fraction) > 0
		end),
		[Children] = {
			half(true),
			half(false),
			-- the hand: a thin bright line from the centre to 12 o'clock, turned with the wedge's edge
			if props.Hand
				then scope:New("Frame")({
					Name = "Hand",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Rotation = scope:Computed(function(use): number
						return use(dial).hand
					end),
					ZIndex = z + 1,
					[Children] = scope:New("Frame")({
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.fromScale(0.5, 0.06),
						Size = UDim2.new(0, 2, 0.44, 0),
						BackgroundColor3 = Theme.Glow.Hot,
						BackgroundTransparency = 0.15,
						BorderSizePixel = 0,
						ZIndex = z + 1,
					}),
				})
				else nil :: any,
		},
	})
end

return CooldownDial
