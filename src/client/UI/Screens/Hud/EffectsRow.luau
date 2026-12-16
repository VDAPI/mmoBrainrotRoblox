--!strict
-- The HUD's effects row over the portrait (cut out of Hud/init by HUD R02 uklad; its place is the console's / a
-- phone's "effects", Logic/HudZones and Logic/PhoneHud). HUD R02 efekty (audit hud.efekty P2, P4, P5):
--   * first the long buffs' gold medallion (Hud/LongBuffs: blessing, elixirs, returning bonus), then the guild's emblem
--     (audit R01 P1), then the effect icons (Hud/EffectIcons) in the rest of the row's width: bad ones first and
--     bigger, '+N' when full;
--   * a phone: bigger icons, at most the bad ones and one green counter of the good ones (a tap lists them).
-- One root of the zone's size, registered in the player's HUD layout (UI/HudSlots "effects").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EffectIcons = require(script.Parent.EffectIcons)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBadge = require(script.Parent.GuildBadge)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local LongBuffs = require(script.Parent.LongBuffs)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local State = require(script.Parent.Parent.Parent.State)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- The icons' sides: about 85 % of the mock-up's (bad 34 / good 28 / capsule 40), the console's row is 34 tall.
local PC = table.freeze({ bad = 30, good = 24, long = 30, guild = 18 })
-- A phone's row (Logic/PhoneHud "effects", 220 x 52): the capsule, three bad ones and the good counter fit.
local PHONE = table.freeze({ bad = 36, good = 30, long = 36, guild = 30 })
local GAP = 6

export type Props = {
	Model: Fusion.UsedAs<Model?>, -- the local character (its effects)
}

local function EffectsRow(scope: Scope, props: Props): Instance
	local compact = PhoneLayout.Compact
	local size = PhoneLayout.Size(scope, "effects", HudSlots.sizeOf(scope, "effects"))
	local guildState = State.Value({ "guild" })
	local inGuild = scope:Computed(function(use): boolean
		local g = use(guildState)
		return type(g) == "table" and g.id ~= nil
	end)

	local function build(spec: typeof(PC), phone: boolean): Instance
		local long, longShown = LongBuffs(scope, { Size = spec.long, LayoutOrder = 1 })
		local icons = EffectIcons(scope, {
			Model = props.Model,
			Size = spec.bad,
			Good = spec.good,
			FoldGood = phone,
			ListUp = not phone, -- the console's row stands over the portrait
			Width = scope:Computed(function(use): number
				local w = use(size).X.Offset
				if use(longShown) then
					w -= spec.long + GAP
				end
				if use(inGuild) then
					w -= spec.guild + GAP
				end
				return math.max(spec.bad, w)
			end),
			Visible = scope:Computed(function(use): boolean
				return use(compact) == phone
			end),
		})
		return scope:New("Frame")({
			Name = if phone then "Phone" else "Wide",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(compact) == phone
			end),
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					Padding = UDim.new(0, GAP),
				}),
				long,
				GuildBadge.new(scope, spec.guild, 2),
				scope:Hydrate(icons)({ LayoutOrder = 3 }),
			},
		})
	end

	local root = scope:New("Frame")({
		Name = "EffectsRow",
		Position = PhoneLayout.Position(scope, "effects", HudSlots.at(scope, "effects")),
		Size = size,
		BackgroundTransparency = 1,
		[Children] = {
			build(PC, false),
			build(PHONE, true),
		},
	})
	HudSlots.bind(scope, "effects", root :: GuiObject)
	return root
end

return EffectsRow
