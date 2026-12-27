--!strict
-- Owner 2026-10-21: the cost of a skill on its slot (Hud/SkillBar, Hud/MobileSkills): a number with a dark outline,
-- blue for mana, yellow for energy (red for health), from props.Cost (SkillController.Cost, the cost the server takes
-- now) through Logic/SkillCostBadge. `Tick` refreshes it (rank, nodes, items, Arcane Charges change it without a state
-- path of their own).
-- Owner 2026-10-21 (Studio, "12 x 12 px, too small"): the number stands on a dark plate edged in the resource's colour,
-- about 17 real pixels tall on any screen (SkillCostBadge.textSize by the UI scale); a bar slot has it half over its
-- top edge (top left), a button of the touch arc on its rim towards the attack button: never over the picture's
-- centre, the cooldown's seconds or the key.
-- HUD R02 (package `pasek`, audit hud.pasek P2 and the critic's second pass): a bar slot puts it on a 12-px plate in
-- its lower left corner (Position / AnchorPoint / TextSize from Hud/SkillBar), and `Short` turns the plate red while
-- the character lacks the resource.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Scale)
local SkillCostBadge = require(ReplicatedStorage.Shared.Logic.SkillCostBadge)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	SkillId: Fusion.UsedAs<string?>,
	Cost: (skillId: string) -> (number, string?),
	Tick: Fusion.UsedAs<any>,
	-- the plate's place in the slot (default: a bar slot's, SkillCostBadge.barPlate) and anchor (default: top left)
	Position: Fusion.UsedAs<UDim2>?,
	AnchorPoint: Fusion.UsedAs<Vector2>?,
	-- the number's size (default: by the UI scale, CostBadge.TextSize)
	TextSize: Fusion.UsedAs<number>?,
	-- HUD R02 (audit hud.pasek P2): the character lacks the resource now: a red plate with a light number (the one
	-- state channel of "no mana / energy"; the slot dims its picture)
	Short: Fusion.UsedAs<boolean>?,
	-- UI review 2 (a bar slot: the cost and the key were two equal plates over the picture's lower third): the bare
	-- outlined number on a thin dark plate without a rim, red while the resource is short
	Plain: boolean?,
}

-- Mana and health a touch lighter (towards the HUD text), so the number reads on the dark plate.
local LIGHTEN = { Mana = 0.3, Energy = 0, Hp = 0.2 }

-- The sizes a bar slot's number takes, by the UI scale (SkillCostBadge.textSize).
local SIZES = { Theme.TextSize.Small, Theme.TextSize.Body, Theme.TextSize.Large }

local PLAIN_ALPHA = 0.25 -- a `Plain` number's plate: the number never dissolves in the picture

local CostBadge = {}

-- The number's size on a bar slot at the UI scale now (~SkillCostBadge.SCREEN_PX real pixels).
function CostBadge.TextSize(scope: Scope): Fusion.Computed<number>
	return scope:Computed(function(use): number
		return SkillCostBadge.textSize(use(Scale.Value), SIZES)
	end)
end

-- How far a bar's plates stand over the slots at the most (Hud/PoolLabel stands higher by this much).
CostBadge.OVERHANG = SkillCostBadge.overhang(Theme.TextSize.Large)

function CostBadge.new(scope: Scope, props: Props): Instance
	-- 2026-12-24 (lagi): the same frozen table while the cost stays the same, so a Tick stops here (Fusion takes a fresh
	-- table for a change and would redo the whole plate)
	local last: { text: string, color: Color3 }? = nil
	local badge = scope:Computed(function(use): { text: string, color: Color3 }?
		use(props.Tick)
		local id = use(props.SkillId)
		if not id then
			return nil
		end
		local cost, resource = props.Cost(id)
		local text = SkillCostBadge.label(cost, resource)
		local key = if resource then SkillCostBadge.COLORS[resource] else nil
		if not text or not key then
			return nil
		end
		local base = (Theme.Resource :: any)[key] :: Color3
		local color = base:Lerp(Theme.Iron.Text, LIGHTEN[key] or 0)
		if last == nil or last.text ~= text or last.color ~= color then
			last = table.freeze({ text = text, color = color })
		end
		return last
	end)
	local size: Fusion.UsedAs<number> = props.TextSize or CostBadge.TextSize(scope)
	local short = scope:Computed(function(use): boolean
		return props.Short ~= nil and use(props.Short) == true
	end)
	local color = scope:Computed(function(use): Color3
		local b = use(badge)
		if use(short) then
			return Theme.Badge.UrgentText
		end
		return if b then b.color else Theme.Iron.Text
	end)
	return scope:New("Frame")({
		Name = "Cost",
		AnchorPoint = props.AnchorPoint or Vector2.zero,
		Position = props.Position or scope:Computed(function(use): UDim2
			local x, y = SkillCostBadge.barPlate(use(size))
			return UDim2.fromOffset(x, y)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, SkillCostBadge.plateHeight(use(size)))
		end),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(short) then Theme.Badge.Urgent else Theme.Iron.Sunken
		end),
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(short) then 0 elseif props.Plain then PLAIN_ALPHA else Theme.BadgeAlpha
		end),
		Visible = scope:Computed(function(use): boolean
			return use(badge) ~= nil
		end),
		ZIndex = 5,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Transparency = scope:Computed(function(use): number
					return if props.Plain and not use(short) then 1 else 0
				end),
				Color = scope:Computed(function(use): Color3
					local b = use(badge)
					if use(short) then
						return Theme.Badge.Urgent:Lerp(Theme.Shade, 0.35)
					end
					return if b then b.color else Theme.Iron.Text
				end),
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, SkillCostBadge.PAD),
				PaddingRight = UDim.new(0, SkillCostBadge.PAD),
			}),
			scope:New("TextLabel")({
				Name = "Number",
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local b = use(badge)
					return if b then b.text else ""
				end),
				TextColor3 = color,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = if props.Plain then 0 else 0.1,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				ZIndex = 5,
			}),
		},
	})
end

return CostBadge
