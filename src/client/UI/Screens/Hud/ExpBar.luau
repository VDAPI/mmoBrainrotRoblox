--!strict
-- The HUD's EXP bar (cut out of Hud/init, HUD R02 uklad, no change of look): the percentage on hover, the points in
-- its tooltip and the EXP freeze's ice cube over its left end.
-- HUD R02 (package `pasek`, audit hud.pasek P6): as wide as the action bar (Logic/HudZones `expBar`), ticks every 10%,
-- the last gain as a bright stretch that fades over GAIN_FADE seconds, one plate on hover "Lv 37 · 63,4% · 12 340 /
-- 19 460" (the tooltip; no second number on the bar), a gold flash of the whole bar at a level up (the medal with the
-- rewards is Hud/LevelUpBanner's, package `komunikaty`). The player may move, scale and hide it (HudSlots "expBar").

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Config = require(ReplicatedStorage.Shared.Config)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local WeeklyClock = require(script.Parent.Parent.Parent.WeeklyClock)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

type Scope = Fusion.Scope<typeof(Fusion)>

local Children = Fusion.Children

local TICKS = 10 -- a tick every 10%
local GAIN_FADE = 2 -- seconds the last gain's stretch stays bright
local FLASH_FADE = 1.2 -- seconds of the level up's gold flash

local function number(scope: Scope, path: { string }): Fusion.Computed<number>
	local value = State.Value(path)
	return scope:Computed(function(use): number
		local v = use(value)
		return if type(v) == "number" then v else 0
	end)
end

local function ExpBar(scope: Scope, _props: {}?): Instance
	local level = number(scope, { "character", "level" })
	local exp = number(scope, { "character", "exp" })
	local need = scope:Computed(function(use): number
		local l = use(level)
		return if l >= Config.MaxLevel then 0 else Exp.expToNext(math.max(1, l))
	end)
	local bar = Bar(scope, {
		Name = "Exp",
		-- UI plan phase 2: thinner and 2 lower (was 16 tall, 4 up): the chat in the lower left corner ends a few pixels
		-- above it (Studio 2026-10-31: they touched); package A: the zone map's EXP line (Logic/HudZones.EXP_BAR)
		Position = HudSlots.at(scope, "expBar"),
		Size = HudSlots.sizeOf(scope, "expBar"),
		Value = exp,
		Max = need,
		Color = Theme.Resource.Exp,
		ShowNumbers = false,
	})
	local strip = bar :: GuiObject

	-- the ticks every 10% (HUD R02)
	for i = 1, TICKS - 1 do
		scope:New("Frame")({
			Name = `Tick{i}`,
			Parent = strip,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.fromScale(i / TICKS, 0),
			Size = UDim2.new(0, 1, 1, 0),
			BackgroundColor3 = Theme.Shade,
			BackgroundTransparency = 0.45,
			BorderSizePixel = 0,
			ZIndex = 4,
		})
	end

	-- the last gain: a bright stretch from the old fill to the new one, fading (HUD R02)
	local gain = scope:New("Frame")({
		Name = "Gain",
		Parent = strip,
		BackgroundColor3 = Theme.Glow.Hot,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ZIndex = 3,
	}) :: Frame
	-- the level up: the whole bar flashes gold
	local flash = scope:New("Frame")({
		Name = "LevelFlash",
		Parent = strip,
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Accent.Hot,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ZIndex = 5,
		[Children] = scope:New("UIStroke")({
			Name = "Glow",
			Color = Theme.Glow.Lamp,
			Thickness = 2,
			Transparency = 1,
		}),
	}) :: Frame
	local glow = flash:FindFirstChild("Glow") :: UIStroke
	local function fade(object: Instance, property: string, seconds: number)
		local tween = TweenService:Create(
			object,
			TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
			{ [property] = 1 }
		)
		tween:Play() -- not kept in the scope: a finished tween goes with the garbage
	end

	local lastLevel = Fusion.peek(level)
	local lastExp = Fusion.peek(exp)
	local function onChange()
		local l, e, n = Fusion.peek(level), Fusion.peek(exp), Fusion.peek(need)
		if l > lastLevel and lastLevel > 0 then
			gain.BackgroundTransparency = 1
			flash.BackgroundTransparency = 0.35
			glow.Transparency = 0
			fade(flash, "BackgroundTransparency", FLASH_FADE)
			fade(glow, "Transparency", FLASH_FADE)
		elseif l == lastLevel and e > lastExp and n > 0 then
			local from = math.clamp(lastExp / n, 0, 1)
			local to = math.clamp(e / n, 0, 1)
			gain.Position = UDim2.fromScale(from, 0)
			gain.Size = UDim2.fromScale(math.max(to - from, 0.004), 1)
			gain.BackgroundTransparency = 0.1
			fade(gain, "BackgroundTransparency", GAIN_FADE)
		end
		lastLevel, lastExp = l, e
	end
	scope:Observer(level):onChange(onChange)
	scope:Observer(exp):onChange(onChange)

	-- one plate on hover (the tooltip): "Lv 37 · 63,4% · 12 340 / 19 460"
	Tooltip.attach(
		scope,
		bar :: GuiObject,
		scope:Computed(function(use): string
			local l = use(level)
			if l >= Config.MaxLevel then
				return Text.get(use, "hud.expMax")
			end
			local pct = Exp.progress(l, use(exp), Config.MaxLevel) * 100
			local mark = Text.get(use, "format.decimal") -- "45,3" in Polish
			return Text.get(use, "hud.expLine", {
				level = l,
				pct = (string.gsub(string.format("%.1f", pct), "%.", mark)),
				exp = Format.number(use(exp)),
				need = Format.number(use(need)),
			})
		end)
	)
	-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze shows as an ice cube over the bar's left end, its tooltip says
	-- where to unfreeze (Logic/ExpFreeze)
	-- (owner 2026-12-11: until character.expFrozenUntil, the tooltip shows the time left; WeeklyClock ticks every 20 s)
	-- HUD R02 (no emoji on the HUD): a small ice-blue diamond plate instead of the cube
	local frozenOld = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local frozenLeft = scope:Computed(function(use): number
		return ExpFreeze.left(use(frozenOld), use(frozenUntil), use(WeeklyClock.Now))
	end)
	local badge = scope:New("TextLabel")({
		Name = "ExpFrozen",
		Parent = bar,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromOffset(2, -2),
		Size = UDim2.fromOffset(18, 18),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = Theme.BadgeAlpha,
		Text = "◆",
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Resource.Shield,
		FontFace = Theme.Fonts.BodyBold,
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return use(frozenLeft) > 0
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			scope:New("UIStroke")({ Color = Theme.Resource.Shield, Thickness = 1 }),
		},
	})
	Tooltip.attach(
		scope,
		badge :: GuiObject,
		scope:Computed(function(use): string
			local key, args = ExpFreeze.leftText(use(frozenLeft))
			return `{Text.get(use, "expfreeze.hud", { left = Text.get(use, key, args) })}\n{Text.get(
				use,
				"expfreeze.hud.info"
			)}`
		end)
	)
	HudSlots.bind(scope, "expBar", strip)
	return bar
end

return ExpBar
