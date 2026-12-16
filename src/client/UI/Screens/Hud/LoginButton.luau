--!strict
-- Login reward button (S100, docs/DESIGN-15.md §5): ☆ right of the portrait, aligned to its bottom (below the elixir
-- icons, above the effect icons), the same on PC and touch; a phone in landscape has it in the menu drawer. UI plan
-- phase 1 (owner 2026-10-31, too much on one screen): shown only while a reward waits, with the "!" badge and a slowly
-- pulsing gold frame; the tooltip names the streak day. Opens the login window (LoginRewardController); the game
-- menu's tile opens it at any time.
-- Owner 2026-11-10 ("too much text"; UI plan package A, a HUD line at most 32 characters): "Daily reward: day 3/7";
-- powroty 2026-12-15: the Wanderer's Calendar, "Kalendarz Wędrowca 9/28".
-- HUD R02 (hud.minimapa P2): no endless pulse and no red "!": an amber spark (a reward waits, nothing is lost) and
-- one 2 s flash of the amber rim when it arrives (UI/MenuAttention.flash); the drawn login icon (hudicons) once loaded.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local MenuAttention = require(script.Parent.Parent.Parent.MenuAttention)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Status: Fusion.UsedAs<LoginReward.Status?>,
	Badge: Fusion.UsedAs<boolean>,
	Open: () -> (),
	Position: UDim2,
}

local SIZE = 44

local function LoginButton(scope: Scope, props: Props): Instance
	local waiting = scope:Computed(function(use): boolean
		return use(props.Badge) == true
	end)
	local flash = MenuAttention.flash(scope, waiting)
	local tooltip = scope:Computed(function(use): string
		local status = use(props.Status)
		if not status then
			return Text.get(use, "login.title")
		end
		return Text.get(
			use,
			if status.claimedToday then "login.buttonDone" else "login.button",
			{ n = status.day, count = LoginReward.FIELDS }
		)
	end)
	return scope:New("Frame")({
		Name = "LoginReward",
		Position = props.Position,
		Size = UDim2.fromOffset(SIZE, SIZE),
		BackgroundTransparency = 1,
		Visible = waiting,
		[Children] = {
			IconButton(scope, {
				Name = "LoginRewardButton",
				Icon = "☆",
				-- HUD R02: the drawn chest (hudicons) once uploaded, else the glyph
				ArtKey = UiArt.hudIcon("login"),
				Size = UDim2.fromOffset(SIZE, SIZE),
				Tooltip = tooltip,
				Spark = waiting,
				OnClick = props.Open,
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

return LoginButton
