--!strict
-- The HUD's effects row (cut out of Hud/init, HUD R02 uklad, no change of look). UI plan phase 2 (one row of effects):
-- PC and tablet show the blessing (star and its time), the guild's emblem, the elixirs and the returning bonus first in
-- the row under the portrait, then at most HudZones.EFFECTS_CAP effect icons (a phone's row fewer) and '+N'.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local BlessingBadge = require(script.Parent.BlessingBadge)
local BlessingIcon = require(script.Parent.BlessingIcon)
local EffectIcons = require(script.Parent.EffectIcons)
local GuildBadge = require(script.Parent.GuildBadge)
local State = require(script.Parent.Parent.Parent.State)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local EFFECT_ICON = 30 -- UI plan phase 2: the effects row's icons (Hud/EffectIcons' default), the elixirs too
-- package A: a phone's effects row (220 wide after the Auto button) holds the blessing, the elixirs and this many
-- effect icons before '+N'
local EFFECTS_PHONE = 3

export type Props = {
	Model: Fusion.UsedAs<Model?>, -- the local character (its effects)
}

local function EffectsRow(scope: Scope, props: Props): Instance
	local myModel = props.Model
	-- audit R01 P1: the guild badge takes one of the effect icons' places in the row
	local effectsCap = PhoneLayout.Pick(scope, EFFECTS_PHONE, HudZones.EFFECTS_CAP)
	local guildState = State.Value({ "guild" })
	local effectsMax = scope:Computed(function(use): number
		local cap = use(effectsCap)
		local g = use(guildState)
		return if type(g) == "table" and g.id ~= nil then math.max(1, cap - 1) else cap
	end)
	return scope:New("Frame")({
		Name = "EffectsRow",
		Position = PhoneLayout.Position(scope, "effects", HudSlots.at(scope, "effects")),
		Size = UDim2.fromOffset(0, 0),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("Frame")({
				Name = "Blessing",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(0, 26),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				[Children] = BlessingBadge.new(scope, 1),
			}),
			-- audit R01 P1: the guild's emblem (its bonus, gold while a feast runs); it takes one effect icon's room, so
			-- the row stays as long as before
			GuildBadge.new(scope, EFFECT_ICON, 2),
			scope:Hydrate(BlessingIcon(scope, UDim2.new(), EFFECT_ICON))({ LayoutOrder = 3 }),
			-- package A: at most HudZones.EFFECTS_CAP icons (a phone's row fewer), then '+N' with the rest
			scope:Hydrate(EffectIcons(scope, {
				Model = myModel,
				Size = EFFECT_ICON,
				Max = effectsMax,
			}))({ LayoutOrder = 4 }),
		},
	})
end

return EffectsRow
