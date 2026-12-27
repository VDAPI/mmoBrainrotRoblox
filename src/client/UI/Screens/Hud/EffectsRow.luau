--!strict
-- The HUD's effects row under the portrait (cut out of Hud/init by HUD R02 uklad; its place is PC's / a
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
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local Scale = require(script.Parent.Parent.Parent.Scale)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local LongBuffs = require(script.Parent.LongBuffs)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local State = require(script.Parent.Parent.Parent.State)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- The icons' sides (PC's row is 34 tall; the seconds hang under it, over the gap to the party rows).
local PC = table.freeze({ bad = 30, good = 30, long = 30, guild = 18 })
-- A phone's row (Logic/PhoneHud "effects", 220 x 52): the capsule, three bad ones and the good counter fit.
local PHONE = table.freeze({ bad = 36, good = 30, long = 36, guild = 30 })
local GAP = 6
local PHONE_PLACE = assert(PhoneHud.place("effects"))
local EDGE = 8 -- the left edge of the zone, where the party starts

export type Props = {
	Model: Fusion.UsedAs<Model?>, -- the local character (its effects)
	AutoShown: Fusion.UsedAs<boolean>, -- a phone: the Auto button stands left of the row (Hud/AutoGroup)
}

local function EffectsRow(scope: Scope, props: Props): Instance
	local compact = PhoneLayout.Compact
	-- owner 2026-12-16 after testing R02 ("very small"): PC's row grows with the portrait (Logic/HudZones.frameScale):
	-- drawn at the zone's size over that scale under a UIScale, so the icons grow too
	local boost = scope:Computed(function(use): number
		if use(compact) or use(HudSlots.Zones).topLeft ~= true then
			return 1
		end
		return HudZones.frameScale((use(Scale.HudSize) :: Vector2).X, false)
	end)
	local zoneSize = HudSlots.sizeOf(scope, "effects")
	-- UI review 2, round 4: a phone without the Auto button starts the row at the edge, over the party
	local free = scope:Computed(function(use): number
		return if use(compact) and not use(props.AutoShown) then PHONE_PLACE.x - EDGE else 0
	end)
	local fullSize = PhoneLayout.Size(
		scope,
		"effects",
		scope:Computed(function(use): UDim2
			local full: UDim2 = use(zoneSize)
			local k = use(boost)
			return UDim2.fromOffset(full.X.Offset / k, full.Y.Offset / k)
		end)
	)
	local size = scope:Computed(function(use): UDim2
		return use(fullSize) + UDim2.fromOffset(use(free), 0)
	end)
	local position = PhoneLayout.Position(scope, "effects", HudSlots.at(scope, "effects"))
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
			Times = true,
			Under = true,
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
					VerticalAlignment = Enum.VerticalAlignment.Top,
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
		Position = scope:Computed(function(use): UDim2
			return use(position) - UDim2.fromOffset(use(free), 0)
		end),
		Size = size,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIScale")({ Scale = boost }),
			build(PC, false),
			build(PHONE, true),
		},
	})
	HudSlots.bind(scope, "effects", root :: GuiObject)
	return root
end

return EffectsRow
