--!strict
-- Season pass button (S152b, docs/DESIGN.md §21b): ❖ under the login reward button ☆ (right of the portrait), the same
-- on PC and touch; a phone in landscape has it in the menu drawer. UI plan phase 1 (owner 2026-10-31, too much on one
-- screen): shown only while a reward waits (Logic/SeasonView.claimCount, also in an ended season's grace days), with
-- the "!" badge and a slowly pulsing brass frame; the tooltip names the tier with the points of the current tier. Opens
-- the season pass window (SeasonController); C and the game menu's tile open it at any time.
-- Owner 2026-11-10 ("too much text"; UI plan package A, a HUD line at most 32 characters): "<season> · 12/30".
-- HUD R02 (hud.minimapa P2): no endless pulse: the number of rewards to claim on an amber badge, red ("!") only in an
-- ended season's grace days (unclaimed rewards are lost), one 2 s flash of the amber rim when a reward arrives.
-- powroty/przepustka 2026-12-15: a thin brass line under the button fills with the points of the current tier (after
-- the last tier: of the next season star), and the tooltip adds the week's challenges.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local MenuAttention = require(script.Parent.Parent.Parent.MenuAttention)
local SeasonState = require(script.Parent.Parent.Parent.SeasonState)
local SeasonView = require(ReplicatedStorage.Shared.Logic.SeasonView)
local Seasons = require(ReplicatedStorage.Shared.Data.Seasons)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Open: () -> (),
	Position: UDim2,
}

local SIZE = 44
local GLYPH = "❖"

local function SeasonButton(scope: Scope, props: Props): Instance
	local view = SeasonState.View
	local badge = scope:Computed(function(use): boolean
		return SeasonView.claimCount(use(view)) > 0
	end)
	local count = scope:Computed(function(use): number
		return SeasonView.claimCount(use(view))
	end)
	-- an ended season's grace days: what is not claimed now is lost
	local urgent = scope:Computed(function(use): boolean
		local v = use(view)
		return v.mode == "grace" and SeasonView.claimCount(v) > 0
	end)
	local flash = MenuAttention.flash(scope, badge)
	local tooltip = scope:Computed(function(use): string
		local v = use(view)
		local def = v.def
		if not def then
			return Text.get(use, "season.window.title")
		end
		local lines = {
			Text.get(use, "season.button", { season = Text.get(use, def.nameKey), tier = v.tier, total = def.tiers }),
		}
		if v.mode == "running" and not v.maxed then
			table.insert(
				lines,
				Text.get(use, "season.button.points", {
					points = Format.number(v.progress),
					tier = Format.number(Seasons.TIER_POINTS),
				})
			)
		end
		if v.mode == "running" and #v.challenges > 0 then
			table.insert(lines, `{Text.get(use, "season.tab.challenges")} {v.weekDone}/{#v.challenges}`)
		end
		local n = SeasonView.claimCount(v)
		if n > 0 then
			table.insert(lines, Text.get(use, "season.button.claim", { n = n }))
		end
		return table.concat(lines, "\n")
	end)
	return scope:New("Frame")({
		Name = "SeasonPass",
		Position = props.Position,
		Size = UDim2.fromOffset(SIZE, SIZE),
		BackgroundTransparency = 1,
		Visible = badge,
		[Children] = {
			IconButton(scope, {
				Name = "SeasonPassButton",
				Icon = GLYPH,
				-- HUD R02: the drawn amber ticket (hudicons) once uploaded, else the old silhouette
				ArtKey = if UiArt.idOf(UiArt.fileOf(UiArt.hudIcon("season")))
					then UiArt.hudIcon("season")
					else UiArt.hud("season"),
				Size = UDim2.fromOffset(SIZE, SIZE),
				Tooltip = tooltip,
				Urgent = urgent,
				Count = count,
				OnClick = props.Open,
			}),
			-- the progress of the current tier (or of the next star)
			scope:New("Frame")({
				Name = "Progress",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 1, 2),
				Size = UDim2.new(1, -8, 0, 4),
				BackgroundColor3 = Theme.Resource.Track,
				BorderSizePixel = 0,
				Visible = scope:Computed(function(use): boolean
					return use(view).mode == "running"
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
					scope:New("Frame")({
						Name = "Fill",
						Size = scope:Computed(function(use): UDim2
							local v = use(view)
							local ratio = if v.maxed
								then v.starProgress / Seasons.STARS.points
								else v.progress / Seasons.TIER_POINTS
							return UDim2.fromScale(math.clamp(ratio, 0, 1), 1)
						end),
						BackgroundColor3 = Theme.Brass.Bright,
						BorderSizePixel = 0,
						[Children] = { scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }) },
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Glow",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Active = false,
				ZIndex = 2,
				Visible = flash,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Glow.Lamp,
						Thickness = Theme.Stroke.Thick,
					}),
				},
			}),
		},
	})
end

return SeasonButton
