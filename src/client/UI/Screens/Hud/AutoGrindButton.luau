--!strict
-- Auto Hunt on the HUD (S134d): right of the Cloak of Luring. Shown while the account has Auto Hunt time in the bank
-- or a hunt runs (never a dead button); under the icon the time possible now (the bank cut by today's cap,
-- Logic/AutoGrind.left). States: hunting (gold frame), off (grey). Click / tap starts or stops it (AutoGrind remote;
-- the server answers with a toast: started on <ground>, or why not).
-- Owner 2026-11-10 ("too much text"; UI plan package A, a HUD tooltip at most 48 characters): the tooltip says the
-- state ("Auto Hunt: hunting"); the bank and today's time left are its details (the details key or a longer press).
-- Package A review (owner 2026-11-10): a press held to read them does not start or stop the hunt on its release.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AutoGrind = require(ReplicatedStorage.Shared.Logic.AutoGrind)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local RequestGuard = require(ReplicatedStorage.Shared.Logic.RequestGuard)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local SIZE = 48
local GLYPH = "×" -- until hudicons/hunt loads (R02 ikony)
local ICON = UiArt.hudIcon("hunt")
local HUNT = Theme.Glyph.Hunt

local function AutoGrindButton(scope: Scope, position: Fusion.UsedAs<UDim2>): Instance
	local bank = State.Value({ "account", "autoGrind" })
	local runtime = State.Value({ "autoGrind" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	-- the clock ticks every few seconds (the UTC day may reset today's cap); the runtime branch updates while hunting
	task.spawn(function()
		while alive do
			task.wait(5)
			if alive then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)

	local hunting = scope:Computed(function(use): boolean
		local rt = use(runtime)
		return type(rt) == "table" and rt.active == true
	end)
	local state = scope:Computed(function(use): AutoGrind.State?
		local s = use(bank)
		return if type(s) == "table" then s else nil
	end)
	local left = scope:Computed(function(use): number
		local rt = use(runtime)
		if type(rt) == "table" and type(rt.left) == "number" then
			return rt.left
		end
		return AutoGrind.left(use(state), use(now))
	end)
	local function timeText(use: Fusion.Use, seconds: number): string
		local key, args = Lure.timeKey(seconds)
		return Text.get(use, key, args)
	end

	-- package A review (owner 2026-11-10, Logic/PotionPress): a touch held for the tooltip was reading it, so its release
	-- does not start or stop the hunt
	local pressedAt: number? = nil
	local pictured = ArtIcon.Shown(scope, ICON)
	local button = scope:New("TextButton")({
		Name = "AutoGrindButton",
		Size = UDim2.fromOffset(SIZE, SIZE),
		AutoButtonColor = true,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Text = scope:Computed(function(use): string
			return if use(pictured) or UiArtState.waiting(use, ICON) then "" else GLYPH
		end),
		TextScaled = true,
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(hunting) then HUNT else Theme.Iron.TextMuted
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
			local wanted = not Fusion.peek(hunting)
			task.spawn(function()
				local ok, err = Net.Invoke("AutoGrind", wanted)
				if ok then
					Sounds.play(if wanted then "success" else "click")
				elseif not RequestGuard.isSilent(err) then
					NetCall.fail(err)
				end
			end)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					return if use(hunting) then Theme.Brass.Bright else Theme.Iron.TextMuted
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 6),
				PaddingRight = UDim.new(0, 6),
			}),
			-- R02 ikony: crossed swords in the green loop, greyed while not hunting
			ArtIcon.Image(scope, {
				Key = ICON,
				Name = "Icon",
				Disabled = scope:Computed(function(use): boolean
					return not use(hunting)
				end),
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, Theme.Corner.Small) -- W28: hover sheen and a sink while held
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			return Text.get(use, "hud.autoGrind", {
				state = Text.get(use, if use(hunting) then "hud.autoGrind.on" else "hud.autoGrind.off"),
			})
		end),
		scope:Computed(function(use): string
			local s = use(state)
			local t = use(now)
			-- walka-A: how to mark the skills the hunt casts
			return Text.get(use, "hud.autoGrind.info", {
				bank = timeText(use, AutoGrind.rollDay(s, t).bank),
				today = timeText(use, AutoGrind.todayLeft(s, t)),
			}) .. "\n" .. Text.get(use, "hud.autoGrind.skills")
		end)
	)

	return scope:New("Frame")({
		Name = "AutoGrind",
		Position = position,
		Size = UDim2.fromOffset(SIZE, SIZE + 20),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			local s = use(state)
			return use(hunting) or (s ~= nil and (s.bank or 0) > 0)
		end),
		[Children] = {
			button,
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(-12, SIZE),
				Size = UDim2.fromOffset(SIZE + 24, 20),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return timeText(use, use(left))
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.3,
			}),
		},
	})
end

return AutoGrindButton
