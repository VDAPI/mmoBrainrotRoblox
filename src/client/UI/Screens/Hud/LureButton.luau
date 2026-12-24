--!strict
-- Cloak of Luring on the HUD (S122, DESIGN-17 §3): right of the login reward button, below the elixir icons. Shown
-- only while the account has cloak time (never a dead button); the time left under the icon. States: on (gold
-- frame), off (grey), paused (on, but the state branch `lure.blocked` names a block: amber frame, dimmed glyph and
-- the reason in the tooltip). Owner 2026-12-11: click / tap USES it (UI/LureUse, like the key V): every ordinary
-- monster around is pulled at once; the cooldown's seconds stand on the button until it is ready again. Switching
-- the cape on and off is in the Dragon Shop (audit R01: no longer in the settings, ustawienia P5).
-- Owner 2026-11-10 ("too much text"; UI plan package A): the tooltip is "Cloak of Luring: on · 2 h" (the time left
-- without its word, it is the countdown under the icon too).
-- Package A review (owner 2026-11-10): paused, the line says "paused" and the block's sentence is its details (it named
-- the cloak twice in up to 90 characters); a press held for the tooltip does not switch the cloak on its release.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local LureUse = require(script.Parent.Parent.Parent.LureUse)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local SIZE = 48
local GLYPH = "◎"
local ART = UiArt.hudIcon("lure")
local CLOAK = Theme.Glyph.Lure
local AMBER = Theme.Glyph.Amber

local function LureButton(scope: Scope, position: Fusion.UsedAs<UDim2>): Instance
	local lure = State.Value({ "account", "lure" })
	local runtime = State.Value({ "lure" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	-- the clock ticks once a second, only while the button is shown (the account has cloak time)
	task.spawn(function()
		while alive do
			task.wait(1)
			local state = Fusion.peek(lure)
			if alive and type(state) == "table" and (state.untilTs or 0) > Fusion.peek(now) then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)

	local left = scope:Computed(function(use): number
		local state = use(lure)
		return Lure.left(if type(state) == "table" then state else nil, use(now))
	end)
	local on = scope:Computed(function(use): boolean
		local state = use(lure)
		return type(state) == "table" and state.on == true
	end)
	local blocked = scope:Computed(function(use): string?
		local rt = use(runtime)
		return if use(on) and type(rt) == "table" and type(rt.blocked) == "string" then rt.blocked else nil
	end)
	local waitFor = scope:Computed(function(use): number
		return LureUse.wait(use(runtime), use(now))
	end)
	local timeText = scope:Computed(function(use): string
		local key, args = Lure.timeKey(use(left))
		return Text.get(use, key, args)
	end)

	local keyLabel = Keybinds.Label(scope, "lure")

	-- package A review (owner 2026-11-10, Logic/PotionPress): a touch held for the tooltip was reading it, so its release
	-- does not switch the cloak
	local pressedAt: number? = nil
	local artShown = ArtIcon.Shown(scope, ART)
	local button = scope:New("TextButton")({
		Name = "LureButton",
		Size = UDim2.fromOffset(SIZE, SIZE),
		AutoButtonColor = true,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Text = scope:Computed(function(use): string
			local w = use(waitFor)
			if w > 0 then
				return tostring(w)
			end
			return if use(artShown) or UiArtState.waiting(use, ART) then "" else GLYPH
		end),
		TextScaled = true,
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(on) then CLOAK else Theme.Iron.TextMuted
		end),
		TextTransparency = scope:Computed(function(use): number
			return if use(blocked) ~= nil or use(waitFor) > 0 then 0.45 else 0
		end),
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if heldFor >= PotionPress.TIP_HOLD then
				return
			end
			LureUse.use()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- 2026-12-24: the horn; grey while the cloak is off, under the seconds of its wait
			ArtIcon.Image(scope, {
				Key = ART,
				Disabled = scope:Computed(function(use): boolean
					return not use(on)
				end),
				Transparency = scope:Computed(function(use): number
					return if use(waitFor) > 0 then 0.7 elseif use(blocked) ~= nil then 0.45 else 0
				end),
				ZIndex = 0,
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					if use(blocked) ~= nil then
						return AMBER
					end
					return if use(on) then Theme.Brass.Bright else Theme.Iron.TextMuted
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 6),
				PaddingRight = UDim.new(0, 6),
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, Theme.Corner.Small) -- W28: hover sheen and a sink while held
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local state = if use(blocked) ~= nil
				then Text.get(use, "hud.lure.paused")
				elseif use(on) then Text.get(use, "hud.lure.on")
				else Text.get(use, "hud.lure.off")
			return Text.get(use, "hud.lure", { state = state, time = use(timeText) })
				.. " · "
				.. Text.get(use, "hud.lure.key", { key = use(keyLabel) })
		end),
		scope:Computed(function(use): string?
			local reason = use(blocked)
			return if reason then Text.get(use, reason) else nil
		end)
	)

	return scope:New("Frame")({
		Name = "Lure",
		Position = position,
		Size = UDim2.fromOffset(SIZE, SIZE + 20),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(left) > 0
		end),
		[Children] = {
			button,
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(-12, SIZE),
				Size = UDim2.fromOffset(SIZE + 24, 20),
				BackgroundTransparency = 1,
				Text = timeText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.3,
			}),
		},
	})
end

return LureButton
