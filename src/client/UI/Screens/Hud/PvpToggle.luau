--!strict
-- PvP switch in the bottom-right corner (DESIGN §3.3). Red glow when enabled, countdown while switching and "forced"
-- in red zones. Clicking during a countdown cancels it. UI plan phase 1 (owner 2026-10-31, too much on one screen):
-- shown only in yellow and red zones and while a switch counts down (Logic/PvpRules.toggleShown); the dot on the
-- portrait tells the state everywhere. UI plan phase 2: a touch screen's only; on PC the dot on the portrait is the
-- switch (the same request, UI/PvpSwitch).
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): on a phone the toggle is a 52 px round button
-- (Logic/PhoneHud `pvp`) with the countdown's seconds inside it and no badge under it (the badge reached the M zone
-- and the open drawer covered it; the drawer now opens left of its button, Hud/init).
-- Owner 2026-11-10 ("too much text"; UI plan package A): the tooltip says the state; the zone's rules are its details
-- (a longer press).
-- Package A review (owner 2026-11-10): the state is the real one (UI/PvpState, the portrait dot's words: "Red zone: PvP
-- is always on"), not the player's own switch, which said "OFF" in a red zone where anyone may attack; and a press held
-- for the tooltip (Logic/PotionPress.TIP_HOLD) was reading it, so its release does not start a switch.
-- 2026-12-15 pvp_ochrona (audit pvp_strefy P2): while the novice shield holds the button shows a shield and a tap asks
-- to take the shield off for good (UI/NoviceShield); the tooltip says "Novice shield up to level 20".

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local NoviceShield = require(script.Parent.Parent.Parent.NoviceShield)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local PvpState = require(script.Parent.Parent.Parent.PvpState)
local PvpSwitch = require(script.Parent.Parent.Parent.PvpSwitch)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local SPOT = HudStack.PVP -- owner 2026-10-21: the corner's places in one module (the mail under it)
local SIZE = SPOT.w
local BADGE = HudStack.PVP_BADGE
local ART = UiArt.hud("pvp") -- S119

export type Props = {
	ShowModal: ((spec: any) -> ())?, -- 2026-12-15 pvp_ochrona: the novice shield's dialog
}

local SHIELD_ART = UiArt.hud("slot_offhand")

local function PvpToggle(scope: Scope, props: Props?): Instance
	local showModal = if props then props.ShowModal else nil
	local novice = PvpState.novice(scope)
	local enabled = State.Value({ "character", "pvpEnabled" })
	local pvp = State.Value({ "pvp" })
	local zone = State.Value({ "zone" })
	local now = scope:Value(Workspace:GetServerTimeNow())

	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 0.1 then
				accumulator = 0
				-- 2026-12-25 (lagi): the clock runs only while a switch counts down
				local state = Fusion.peek(pvp)
				if type(state) == "table" and state.switchAt and state.pendingTarget ~= nil then
					now:set(Workspace:GetServerTimeNow())
				end
			end
		end)
	)
	scope:Observer(pvp):onChange(function()
		now:set(Workspace:GetServerTimeNow())
	end)

	local zoneType = scope:Computed(function(use): string
		local z = use(zone)
		return if z then z.pvp else "green"
	end)
	local isOn = scope:Computed(function(use): boolean
		local z = use(zoneType)
		if use(novice) then
			return false
		elseif z == "red" then
			return true
		elseif z == "green" then
			return false
		end
		return use(enabled) == true
	end)
	local remaining = scope:Computed(function(use): number?
		local state = use(pvp)
		if state and state.switchAt and state.pendingTarget ~= nil then
			return math.max(0, state.switchAt - use(now))
		end
		return nil
	end)

	-- a touch's start, so a release after the tooltip's hold does nothing
	local pressedAt: number? = nil
	local function press(input: InputObject)
		pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
	end
	local function click()
		local heldFor = if pressedAt then os.clock() - pressedAt else 0
		pressedAt = nil
		if heldFor >= PotionPress.TIP_HOLD then
			return
		end
		if Fusion.peek(novice) then
			NoviceShield.confirm(showModal)
			return
		end
		PvpSwitch.request() -- UI plan phase 2: the same request as the portrait's dot (UI/PvpSwitch)
	end

	local glyphColor = scope:Computed(function(use): Color3
		if use(zoneType) == "green" then
			return Theme.Iron.TextMuted
		end
		return if use(isOn) then Theme.Iron.Text else Theme.Iron.Heading
	end)
	local art = scope:Computed(function(use): string
		return if use(isOn) then ART else SHIELD_ART -- owner 2026-12-27: swords = on, a shield = off
	end)
	local artShown = ArtIcon.Shown(scope, art)
	local button = scope:New("TextButton")({
		Name = "PvpToggle",
		-- W29: under the menu drawer button left of the minimap on a phone in landscape (Logic/PhoneHud)
		AnchorPoint = PhoneLayout.Anchor(scope, "pvp", Vector2.new(1, 1)),
		Position = PhoneLayout.Position(scope, "pvp", UDim2.new(1, -SPOT.right, 1, -SPOT.bottom)),
		Size = PhoneLayout.Size(scope, "pvp", UDim2.fromOffset(SIZE, SIZE)),
		-- UI plan phase 2: a touch screen's only (PC clicks the dot on the portrait, Hud/init)
		Visible = scope:Computed(function(use): boolean
			local state = use(pvp)
			local z = use(zone)
			return use(Device.Touch) == true
				and PvpRules.toggleShown(
					if type(z) == "table" then z.pvp else nil,
					if type(state) == "table" then state.pendingTarget else nil
				)
		end),
		AutoButtonColor = false,
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(isOn) then
				return Theme.Iron.Danger:Lerp(Theme.Iron.Surface, 0.35)
			end
			return Theme.Iron.Surface
		end),
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(zoneType) == "green" then 0.45 else 0.05
		end),
		Text = scope:Computed(function(use): string
			if use(artShown) or UiArtState.waiting(use, use(art)) then
				return ""
			end
			return if use(isOn) then "×" else "⬢"
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Title,
		TextColor3 = glyphColor,
		[OnEvent("InputBegan")] = press,
		[OnEvent("Activated")] = click,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			-- S119: the PvP silhouette in the colour of the state once loaded.
			ArtIcon.Image(scope, {
				Key = art,
				Tint = glyphColor,
				Size = UDim2.fromScale(0.6, 0.6),
				Position = UDim2.fromScale(0.5, 0.5),
				AnchorPoint = Vector2.new(0.5, 0.5),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(isOn) then 4 else Theme.Stroke.Normal
				end),
				Color = scope:Computed(function(use): Color3
					if use(novice) then
						return Theme.Pvp.Novice
					end
					return if use(isOn) then Theme.Zone.Red else Theme.Iron.Rule
				end),
			}),
			-- package A: a phone's countdown inside the button, over its picture
			scope:New("TextLabel")({
				Name = "Countdown",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = 0.15,
				ZIndex = 3,
				Visible = scope:Computed(function(use): boolean
					return use(PhoneLayout.Compact) and use(remaining) ~= nil
				end),
				Text = scope:Computed(function(use): string
					local left = use(remaining)
					return if left then tostring(math.ceil(left)) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Title,
				TextColor3 = Theme.Iron.Text,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
			-- Countdown / "forced" badge under the button (PC and a tablet; package A: not on a phone).
			scope:New("TextLabel")({
				Name = "Badge",
				-- W29: under the button, as wide as it, on a phone in landscape (above it the drawer button)
				-- owner 2026-10-21: PC and tablet under the toggle too, right-aligned with it and as wide as its text
				-- (centred above it the text ran past the screen's edge; the mail has its own slot under it,
				-- Logic/HudStack)
				AnchorPoint = PhoneLayout.Pick(scope, Vector2.new(0.5, 0), Vector2.new(1, 0)),
				Position = PhoneLayout.Pick(scope, UDim2.new(0.5, 0, 1, 4), UDim2.new(1, 0, 1, BADGE.gap)),
				Size = PhoneLayout.Pick(scope, UDim2.fromOffset(SIZE, 24), UDim2.fromOffset(0, BADGE.h)),
				AutomaticSize = PhoneLayout.Pick(scope, Enum.AutomaticSize.None, Enum.AutomaticSize.X),
				TextScaled = PhoneLayout.Compact,
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Visible = scope:Computed(function(use): boolean
					return not use(PhoneLayout.Compact)
						and not use(novice)
						and (use(remaining) ~= nil or use(zoneType) == "red")
				end),
				Text = scope:Computed(function(use): string
					local left = use(remaining)
					if left then
						return Text.get(use, "pvp.countdown", { seconds = math.ceil(left) })
					end
					return Text.get(use, "pvp.forced")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Small),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					scope:New("UISizeConstraint")({
						MinSize = Vector2.new(SIZE, 0),
						MaxSize = Vector2.new(BADGE.w, BADGE.h),
					}),
				},
			}),
		},
	})

	-- owner 2026-10-22: the HUD column stays above the toggle and its badge where they really stand (UI/HudSlots)
	HudSlots.corner(scope, button :: GuiObject)
	local badge = button:FindFirstChild("Badge")
	if badge and badge:IsA("GuiObject") then
		HudSlots.corner(scope, badge)
	end
	local indicator = PvpState.indicator(scope)
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local left = use(remaining)
			if left then
				return Text.get(use, "pvp.dot.switchingIn", { seconds = math.ceil(left) })
			end
			return Text.get(use, `pvp.dot.{use(indicator)}`, { level = Config.PvpProtection.noviceLevel })
		end),
		scope:Computed(function(use): string
			if use(novice) then
				return Text.get(use, "pvp.novice.info")
			end
			return Text.get(use, `pvp.rules.{use(zoneType)}`)
		end)
	)
	return button
end

return PvpToggle
