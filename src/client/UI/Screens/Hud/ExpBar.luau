--!strict
-- The HUD's EXP bar (cut out of Hud/init, HUD R02 uklad, no change of look): the percentage on hover, the points in
-- its tooltip and the EXP freeze's ice cube over its left end.
-- HUD R02 (package `pasek`, audit hud.pasek P6): as wide as the action bar (Logic/HudZones `expBar`), ticks every 10%,
-- the last gain as a bright stretch that fades over GAIN_FADE seconds, one plate on hover "Lv 37 · 63,4% · 12 340 /
-- 19 460" (the tooltip; no second number on the bar), a gold flash of the whole bar at a level up (the medal with the
-- rewards is UI/LevelUpCard's, start-R02). The player may move, scale and hide it (HudSlots "expBar").
-- start-R02 (audit "start_wow" P5) named the nearest level that brings something in a line over the bar's right end; it
-- stood on the second flask's key, so since UI review 2 (2026-12-27) it is the second line of the bar's tooltip.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Config = require(ReplicatedStorage.Shared.Config)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local WeeklyClock = require(script.Parent.Parent.Parent.WeeklyClock)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local Unlocks = require(ReplicatedStorage.Shared.Logic.Unlocks)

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
		Size = UDim2.fromScale(1, 1),
		Value = exp,
		Max = need,
		Color = Theme.Resource.Exp,
		ShowNumbers = false,
	})
	local strip = bar :: GuiObject
	-- the bar clips what it holds: the share beside it stands in this frame
	local holder = scope:New("Frame")({
		Name = "ExpBar",
		Position = HudSlots.at(scope, "expBar"),
		Size = HudSlots.sizeOf(scope, "expBar"),
		BackgroundTransparency = 1,
		[Children] = bar,
	}) :: GuiObject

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

	-- "Lv 70: World boss, Gift": the nearest level that brings something (nil: none left)
	local function nextLine(use: Fusion.Use): string?
		local n = Unlocks.nextReward(use(level))
		if n == nil then
			return nil
		end
		local names: { string } = {}
		for _, id in n.ids do
			local e = Unlocks.get(id)
			if e then
				table.insert(names, Text.get(use, e.nameKey))
			end
		end
		if n.gift then
			table.insert(names, Text.get(use, "hud.next.gift"))
		end
		return Text.get(use, "hud.next", { level = n.level, what = table.concat(names, ", ") })
	end

	-- one plate on hover (the tooltip): "Lv 37 · 63,4% · 12 340 / 19 460", the next reward under it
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
			local nextUp = nextLine(use)
			return Text.get(use, "hud.expLine", {
				level = l,
				pct = (string.gsub(string.format("%.1f", pct), "%.", mark)),
				exp = Format.number(use(exp)),
				need = Format.number(use(need)),
			}) .. (if nextUp then `\n{nextUp}` else "")
		end)
	)
	-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze shows as an ice cube over the bar's left end, its tooltip says
	-- where to unfreeze (Logic/ExpFreeze)
	-- (owner 2026-12-11: until character.expFrozenUntil, the tooltip shows the time left; WeeklyClock ticks every 20 s)
	-- 2026-12-24: the drawn ice block (hudicons/freeze) on its plate
	local frozenOld = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local frozenLeft = scope:Computed(function(use): number
		return ExpFreeze.left(use(frozenOld), use(frozenUntil), use(WeeklyClock.Now))
	end)
	local badge = scope:New("Frame")({
		Name = "ExpFrozen",
		Parent = bar,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromOffset(2, -2),
		Size = UDim2.fromOffset(18, 18),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = Theme.BadgeAlpha,
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return use(frozenLeft) > 0
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			scope:New("UIStroke")({ Color = Theme.Resource.Shield, Thickness = 1 }),
			ArtIcon(scope, {
				Key = UiArt.hudIcon("freeze"),
				Glyph = "◆",
				GlyphColor = Theme.Resource.Shield,
				Size = UDim2.fromScale(1, 1),
				ZIndex = 6,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Caption },
			}),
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
	-- UI review 2: the share inside the bar's right end (a phone's bar fills the edge: its tooltip says it)
	scope:New("TextLabel")({
		Name = "Share",
		Parent = holder,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -8, 0.5, 0),
		Size = UDim2.fromOffset(40, 16),
		BackgroundTransparency = 1,
		Visible = PhoneLayout.Pick(scope, false, true),
		Text = scope:Computed(function(use): string
			local l = use(level)
			if l >= Config.MaxLevel then
				return ""
			end
			return `{math.floor(Exp.progress(l, use(exp), Config.MaxLevel) * 100)}%`
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = scope:Computed(function(use): number
			return Scale.text(use, Theme.TextSize.Tiny)
		end),
		TextColor3 = Theme.Iron.Text,
		TextXAlignment = Enum.TextXAlignment.Right,
		ZIndex = 7,
		[Children] = scope:New("UIStroke")({ Thickness = 1.5, Color = Theme.Shade }),
	})
	HudSlots.bind(scope, "expBar", holder)

	return holder
end

return ExpBar
