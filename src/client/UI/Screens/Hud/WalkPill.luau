--!strict
-- Owner 2026-12-07 ("let me switch off Go from the game view"): while the character walks by itself, the guide's "Walk"
-- (UI/NavTarget.Walking) or the run to a clicked enemy (NavTarget.Approach), a small pill "Idź: <target> ×" stands in
-- the cast line (Logic/HudZones `castLine`, a phone's `castBar` place), where the eye already looks; a click or a tap on
-- it stops the walk (`OnStop`). The cast bar wins the line while a cast runs. Its tooltip names the other ways to stop
-- (Esc, moving; a click on the ground stops it too).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local NavTarget = require(script.Parent.Parent.Parent.NavTarget)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local MAX_WIDTH = 220
local ICON = 18 -- R02 ikony: footprints before the text (nothing until hudicons/walk loads)
local ICON_KEY = UiArt.hudIcon("walk")

local WalkPill = {}

-- What the pill names: the guide's target while it walks, else the enemy of the run; nil = no automatic walk.
function WalkPill.label(scope: Scope): Fusion.Computed<string?>
	return scope:Computed(function(use): string?
		local target = use(NavTarget.Target)
		if use(NavTarget.Walking) and target then
			return if target.label then target.label elseif target.labelKey then Text.get(use, target.labelKey) else ""
		end
		return use(NavTarget.Approach)
	end)
end

function WalkPill.new(
	scope: Scope,
	position: Fusion.UsedAs<UDim2>,
	busy: Fusion.UsedAs<boolean>,
	onStop: () -> ()
): Instance
	local label = WalkPill.label(scope)
	local pictured = ArtIcon.Shown(scope, ICON_KEY)
	local room = scope:Computed(function(use): number
		return if use(pictured) then ICON + 4 else 0
	end)
	local button = scope:New("TextButton")({
		Name = "WalkPill",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = position,
		-- measured (UI/TextMeasure) with its side padding: AutomaticSize rounded it short under the UI scale ("…")
		Size = scope:Computed(function(use): UDim2
			local name = use(label)
			local text = if name then Text.get(use, "nav.pill", { name = name }) else ""
			local width = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small)
			return UDim2.fromOffset(width + 2 * (Theme.Padding.Small + 4) + use(room), Theme.Size.MinTouch - 8)
		end),
		AutoButtonColor = true,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Text = scope:Computed(function(use): string
			local name = use(label)
			return if name then Text.get(use, "nav.pill", { name = name }) else ""
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Brass.Bright,
		TextTruncate = Enum.TextTruncate.AtEnd,
		Visible = scope:Computed(function(use): boolean
			return use(label) ~= nil and not use(busy)
		end),
		[OnEvent("Activated")] = onStop,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIPadding")({
				PaddingLeft = scope:Computed(function(use): UDim
					return UDim.new(0, Theme.Padding.Small + 4 + use(room))
				end),
				PaddingRight = UDim.new(0, Theme.Padding.Small + 4),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			ArtIcon.Image(scope, {
				Key = ICON_KEY,
				Name = "Icon",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(0, -4, 0.5, 0),
				Size = UDim2.fromOffset(ICON, ICON),
			}),
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(MAX_WIDTH, math.huge) }),
		},
	})
	Tooltip.attach(scope, button :: any, Text.T(scope, "nav.pillTip"))
	return button
end

return WalkPill
