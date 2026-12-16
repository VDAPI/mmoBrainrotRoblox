--!strict
-- PvP state dot next to a name (S18, DESIGN §3.3): green off, red on / forced, orange pulsing while
-- switching, grey with a padlock when it cannot change. Hover / long press explains the state.
-- 2026-12-15 pvp_ochrona (audit pvp_strefy P2): blue with a shield while the novice shield holds (state "novice").

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.ArtIcon)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	State: Fusion.UsedAs<string>, -- PvpRules.Indicator
	Size: number?,
	Position: UDim2?,
	AnchorPoint: Vector2?,
	LayoutOrder: number?,
	Tooltip: boolean?,
}

-- S135: colours from Data/UiPalette (zone, pvp)
local COLORS: { [string]: Color3 } = {
	off = Theme.Zone.Green,
	on = Theme.Zone.Red,
	forced = Theme.Zone.Red,
	switching = Theme.Pvp.Switching,
	locked = Theme.Pvp.Locked,
	novice = Theme.Pvp.Novice,
}

local function PvpDot(scope: Scope, props: Props): Frame
	local size = props.Size or 14
	local pulse = scope:Value(0)
	local clock = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			if Fusion.peek(props.State) == "switching" then
				clock += dt
				pulse:set(0.5 + 0.5 * math.sin(clock * 8))
			elseif Fusion.peek(pulse) ~= 0 then
				pulse:set(0)
			end
		end)
	)
	local dot = scope:New("Frame")({
		Name = "PvpDot",
		AnchorPoint = props.AnchorPoint or Vector2.new(0, 0.5),
		Position = props.Position or UDim2.new(),
		LayoutOrder = props.LayoutOrder or 0,
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = scope:Computed(function(use): Color3
			return COLORS[use(props.State)] or COLORS.off
		end),
		BackgroundTransparency = scope:Computed(function(use): number
			return use(pulse) * 0.6
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			scope:New("UIStroke")({ Color = Theme.Shade, Thickness = 1.5 }),
			ArtIcon(scope, {
				Name = "Lock",
				Key = UiArt.hud("lock"), -- S119
				Glyph = "■",
				GlyphColor = Theme.Iron.Text,
				ImageScale = 0.75,
				Size = UDim2.fromScale(1, 1),
				Visible = scope:Computed(function(use): boolean
					return use(props.State) == "locked"
				end),
				Label = { TextScaled = true },
			}),
			ArtIcon(scope, {
				Name = "Shield",
				Key = UiArt.hud("slot_offhand"), -- the shield silhouette of the equipment slot
				Glyph = "⬢",
				GlyphColor = Theme.Iron.Text,
				ImageScale = 0.75,
				Size = UDim2.fromScale(1, 1),
				Visible = scope:Computed(function(use): boolean
					return use(props.State) == "novice"
				end),
				Label = { TextScaled = true },
			}),
		},
	}) :: Frame
	if props.Tooltip ~= false then
		Tooltip.attach(
			scope,
			dot,
			scope:Computed(function(use): string
				return Text.get(use, `pvp.dot.{use(props.State)}`, { level = Config.PvpProtection.noviceLevel })
			end)
		)
	end
	return dot
end

return PvpDot
