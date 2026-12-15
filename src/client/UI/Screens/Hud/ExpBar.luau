--!strict
-- The HUD's EXP bar (cut out of Hud/init, HUD R02 uklad, no change of look): the percentage on hover, the points in
-- its tooltip and the EXP freeze's ice cube over its left end.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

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
	-- UI plan phase 2 (Studio audit 2026-10-31, too many numbers at rest): the percentage only while the pointer is over
	-- the bar (the tooltip adds the points); a touch screen shows it in the tooltip of a long press
	local hovered = scope:Value(false)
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
		Label = scope:Computed(function(use): string
			if not use(hovered) then
				return ""
			end
			if use(level) >= Config.MaxLevel then
				return Text.get(use, "hud.expMax")
			end
			local pct = Exp.progress(use(level), use(exp), Config.MaxLevel) * 100
			local mark = Text.get(use, "format.decimal") -- "45,3" in Polish
			return Text.get(use, "hud.expPct", { pct = (string.gsub(string.format("%.1f", pct), "%.", mark)) })
		end),
	})
	local strip = bar :: GuiObject
	table.insert(
		scope,
		strip.MouseEnter:Connect(function()
			hovered:set(true)
		end)
	)
	table.insert(
		scope,
		strip.MouseLeave:Connect(function()
			hovered:set(false)
		end)
	)
	Tooltip.attach(
		scope,
		bar :: GuiObject,
		scope:Computed(function(use): string
			return Text.get(use, "hud.expTooltip", {
				exp = Format.number(use(exp)),
				need = Format.number(use(need)),
			})
		end)
	)
	-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze shows as an ice cube over the bar's left end, its tooltip says
	-- where to unfreeze (Logic/ExpFreeze)
	-- (owner 2026-12-11: until character.expFrozenUntil, the tooltip shows the time left; WeeklyClock ticks every 20 s)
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
		Size = UDim2.fromOffset(20, 20),
		BackgroundTransparency = 1,
		Text = "🧊",
		TextSize = Theme.TextSize.Body,
		FontFace = Theme.Fonts.BodyBold,
		ZIndex = 5,
		Visible = scope:Computed(function(use): boolean
			return use(frozenLeft) > 0
		end),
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
	return bar
end

return ExpBar
