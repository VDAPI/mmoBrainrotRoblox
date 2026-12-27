--!strict
-- Shop audit 2026-12-15 (P3): the Monk of Oblivion's EXP freeze in its own window (it was four buttons with short prices
-- in his dialog). Drawn by Components/VendorShop like every trader: one card per time (Config.ExpFreeze.options) with
-- its price and its gold for one hour (Logic/ExpFreeze.perHour) to compare; while frozen a card on top says how long
-- it still lasts and unfreezes early. The purchase and the unfreezing ask first (NpcController, the same modals as
-- before); the server checks again (ExpFreezeService). Buying works only at the monk.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local ClockText = require(script.Parent.Parent.ClockText)
local Config = require(ReplicatedStorage.Shared.Config)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)
local WeeklyClock = require(script.Parent.Parent.WeeklyClock)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	Buy: (optionId: string) -> (), -- asks with the time and the price, then BuyExpFreeze
	Unfreeze: () -> (), -- asks, then UnfreezeExp
}

local MONK = "oblivion_monk"

local function icon(glyph: string, key: string?): (s: Scope, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		return ArtIcon(s, {
			Key = key or UiArt.service("expfreeze"),
			Glyph = glyph,
			GlyphColor = Theme.Paper.Heading,
			Size = UDim2.fromOffset(size, size),
		})
	end
end

-- "28.12, 18:05" in the player's own time
local function dateText(t: number): string
	return `{os.date("%d.%m", t) :: string}, {ClockText.hhmm(t)}`
end

local function ExpFreezeWindow(scope: Scope, props: Props): Fusion.Child
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local frozenOld = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	-- the time left in whole minutes (the shared 20 s clock; the cards rebuild only when the text changes)
	local left = scope:Computed(function(use): number
		local seconds = ExpFreeze.left(use(frozenOld), use(frozenUntil), use(WeeklyClock.Now))
		return if seconds == math.huge then seconds else math.ceil(seconds / 60) * 60
	end)

	-- the clock in whole minutes: the cards rebuild once a minute, not on every tick
	local minute = scope:Computed(function(use): number
		return use(WeeklyClock.Now) // 60 * 60
	end)

	local groups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		if use(left) > 0 then
			table.insert(out, { Id = "now", Title = Text.get(use, "expfreeze.group.now") })
		end
		table.insert(out, { Id = "buy", Title = Text.get(use, "expfreeze.group.buy") })
		return out
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local lvl = use(level) or 1
		local purse = use(gold) or 0
		local seconds = use(left)
		local away = use(props.NpcId) ~= MONK
		local out: { VendorShop.Entry } = {}
		if seconds > 0 then
			local key, args = ExpFreeze.leftText(seconds)
			table.insert(out, {
				Key = "now",
				Group = "now",
				Name = Text.get(use, "expfreeze.frozen", { left = Text.get(use, key, args) }),
				Icon = icon("✽", UiArt.hudIcon("freeze")), -- R02b: no colour emoji
				Caption = Text.get(use, key, args),
				Note = Text.get(use, "expfreeze.frozenNote"),
				Actions = {
					{
						Text = Text.get(use, "expfreeze.offConfirm"),
						Variant = "secondary",
						Disabled = away,
						Run = function()
							props.Unfreeze()
						end,
					},
				},
			})
		end
		for _, option in Config.ExpFreeze.options do
			local ok, err, price = ExpFreeze.checkFreeze(lvl, option.id, seconds, purse, Config.MaxLevel)
			-- how much cheaper an hour is than in the shortest time
			local shortest = ExpFreeze.perHour(lvl, Config.ExpFreeze.options[1].id)
			local off = if shortest > 0
				then math.floor((1 - ExpFreeze.perHour(lvl, option.id) / shortest) * 100 + 0.5)
				else 0
			local hour = Text.get(use, "expfreeze.perHour", { gold = Format.number(ExpFreeze.perHour(lvl, option.id)) })
			table.insert(out, {
				Key = option.id,
				Group = "buy",
				Name = Text.get(use, `expfreeze.option.{option.id}`),
				BarName = Text.get(use, "expfreeze.bar", { time = Text.get(use, `expfreeze.option.{option.id}`) }),
				Big = true,
				Line = hour,
				Price = { currency = "gold", amount = price },
				Icon = icon("∞"),
				Dim = not ok,
				Badge = if off > 0 then `−{off}%` else nil,
				BadgeColor = Theme.Paper.Success,
				-- why not in red (too long, the top level, too little gold), else until when it would last
				Note = if ok
					then Text.get(use, "expfreeze.until", {
						date = dateText(ExpFreeze.extendedUntil(use(frozenUntil), use(minute), option.id)),
					})
					else VendorShop.red(Text.get(use, err or "error.internal")),
				Actions = {
					{
						Text = Text.get(use, if seconds > 0 then "expfreeze.add" else "expfreeze.buy"),
						Width = 210, -- the label and the week's price
						-- too little gold still opens the question (it says why); a rule that never passes does not
						Disabled = away or (not ok and err ~= "shop.error.gold"),
						Run = function()
							props.Buy(option.id)
						end,
					},
				},
			})
		end
		return out
	end)

	return VendorShop.new(scope, {
		Groups = groups,
		Entries = entries,
		Wallet = scope:Computed(function(use): { VendorShop.Price }
			return { { currency = "gold", amount = use(gold) or 0 } }
		end),
		Line = scope:Computed(function(use): string?
			return Text.get(use, if use(props.NpcId) == MONK then "expfreeze.line" else "expfreeze.atMonk")
		end),
		LineColor = scope:Computed(function(use): Color3?
			return if use(props.NpcId) == MONK then nil else Theme.Paper.Warning
		end),
		Info = scope:Computed(function(use): string?
			return Text.get(use, "expfreeze.info")
		end),
	})
end

return ExpFreezeWindow
