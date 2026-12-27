--!strict
-- VIP window (DESIGN-17 §2, S121): the status (subscription, "VIP forever" or none) with "Subscribe" (or "Soon"
-- without an id on a live server), the benefits (Logic/Vip.BENEFITS: numbers from Config.Vip), today's state (shards,
-- free respawn, the free return to the city with its countdown) and the cosmetic of the month with the VIP cosmetics
-- the account already has. PC: two columns (benefits left, today and the month right); phone: one scrolling column.
-- Opened from the game menu, the Passes tab of the Dragon Shop and the VIP card there; no key. The server decides
-- everything (MonetizationService, VipService); this window only shows the replicated branches and asks.

local MarketplaceService = game:GetService("MarketplaceService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Cards = require(script.Parent.PremiumShop.Cards)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Device = require(script.Parent.Parent.Device)
local DyeLook = require(script.Parent.Parent.DyeLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local Products = require(ReplicatedStorage.Shared.Data.Products)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Vip = require(ReplicatedStorage.Shared.Logic.Vip)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	OpenWardrobe: (() -> ())?,
}

export type VipBranch = { active: boolean?, sub: boolean?, pass: boolean?, renewing: boolean?, endsAt: number? }

local VipWindow = {}

local function branch(value: any): VipBranch
	return if type(value) == "table" then value else {}
end

-- "dd.mm.yyyy" of a UTC time.
function VipWindow.date(t: number): string
	local year, month, day = Time.civil(t)
	return string.format("%02d.%02d.%04d", day, month, year)
end

-- "dd.mm" of a UTC time (the status line).
local function shortDate(t: number): string
	local _, month, day = Time.civil(t)
	return string.format("%02d.%02d", day, month)
end

-- AUD-sklep (audit vip P5): a subscription that will not renew (the status line turns yellow).
function VipWindow.ending(vip: VipBranch): boolean
	return vip.sub == true and vip.renewing == false
end

-- The status line of the VIP branch (also the VIP card of the shop). AUD-sklep (audit vip P5): "Active · renews on
-- 15.01" or "Active · ends on 15.01"; the date is the end of the paid cycle (CycleEndTime).
function VipWindow.statusText(use: Fusion.Use, vip: VipBranch): string
	if vip.sub then
		if vip.endsAt and vip.renewing ~= nil then
			local key = if vip.renewing then "vip.status.renewsOn" else "vip.status.endsOn"
			return Text.get(use, key, { date = shortDate(vip.endsAt) })
		end
		return Text.get(use, "vip.status.sub")
	elseif vip.pass or vip.active then
		return Text.get(use, "vip.status.pass")
	end
	return Text.get(use, "vip.status.none")
end

-- Whether "Subscribe" can be offered here (Studio simulates; an empty id on a live server shows "Soon").
function VipWindow.subscribeSoon(): boolean
	local sub = Products.getSubscription("vip")
	return sub == nil or Premium.subscriptionState(sub, RunService:IsStudio()) == "soon"
end

-- AUD-sklep (2026-12-15, audit vip P4): the subscription's price from Roblox (DisplayPrice of
-- MarketplaceService:GetSubscriptionProductInfoAsync, asked once per session in pcall; never typed in), nil until known.
local priceScope = Fusion.scoped(Fusion)
local price: Fusion.Value<string?> = priceScope:Value(nil :: string?)
local priceAsked = false

local function askPrice()
	if priceAsked then
		return
	end
	priceAsked = true
	local sub = Products.getSubscription("vip")
	if not sub or sub.subscriptionId == "" then
		return
	end
	task.spawn(function()
		local ok, info = pcall(function(): any
			-- typed as any: the subscription API may be missing from the analyzer's type definitions
			return (MarketplaceService :: any):GetSubscriptionProductInfoAsync(sub.subscriptionId)
		end)
		local shown = if ok and type(info) == "table" then info.DisplayPrice else nil
		if type(shown) == "string" and shown ~= "" then
			price:set(shown)
		else
			priceAsked = false -- try again next time a button is built
		end
	end)
end

-- "Subscribe · <price> / month" / "Soon" (hidden while VIP is active). `width` and `layout` place it.
function VipWindow.subscribeButton(scope: Scope, vip: Fusion.UsedAs<any>, props: { [string]: any }): Instance
	local soon = VipWindow.subscribeSoon()
	if not soon then
		askPrice()
	end
	local button = Button(scope, {
		Variant = "primary",
		Text = scope:Computed(function(use): string
			if soon then
				return Text.get(use, "premium.soon")
			end
			local shown = use(price)
			if shown then
				return Text.get(use, "premium.subscribe.price", { price = shown })
			end
			return Text.get(use, "premium.subscribe")
		end),
		Disabled = soon,
		Size = props.Size,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		TextSize = Theme.TextSize.Small,
		Visible = scope:Computed(function(use): boolean
			return branch(use(vip)).active ~= true
		end),
		OnClick = function()
			Cards.invoke("BuySubscription", "vip")
		end,
	})
	if soon then
		Tooltip.attach(scope, button :: GuiObject, Text.T(scope, "premium.soon.hint"))
	end
	return button
end

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

local function header(scope: Scope, order: number, key: string): Instance
	return label(scope, {
		LayoutOrder = order,
		Text = Text.T(scope, key),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Paper.Heading,
	})
end

-- A panel holding rows one under another.
local function panel(scope: Scope, order: number, children: { any }, visible: Fusion.UsedAs<boolean>?): Instance
	local list: { any } = {
		scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
		scope:New("UIPadding")({
			PaddingTop = UDim.new(0, 10),
			PaddingBottom = UDim.new(0, 10),
			PaddingLeft = UDim.new(0, 12),
			PaddingRight = UDim.new(0, 12),
		}),
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
	}
	for _, child in children do
		table.insert(list, child)
	end
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		Visible = visible,
		[Children] = list :: any,
	})
end

-- The picture of a benefit (Logic/Vip.BENEFITS keys; the shards show the currency's own).
local BENEFIT_ART: { [string]: string } = {
	title = UiArt.hudIcon("title"),
	alchemy = UiArt.hudIcon("alchemy"),
	auction = UiArt.hudIcon("trade"),
	recall = UiArt.hudIcon("recall"),
	respawn = UiArt.hudIcon("revive"),
	month = UiArt.hudIcon("wardrobe"),
}

-- One benefit: a picture and the text with its numbers (fractions with the language's decimal mark).
local function benefitRow(scope: Scope, order: number, row: Vip.Benefit): Instance
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			(if row.key == "shards"
				then CurrencyIcon(scope, {
					Currency = "dragon",
					Position = UDim2.fromOffset(2, 0),
					Size = UDim2.fromOffset(24, 24),
				})
				else ArtIcon(scope, {
					Key = BENEFIT_ART[row.key],
					Glyph = row.icon,
					GlyphColor = Theme.Paper.Heading,
					Position = UDim2.fromOffset(2, 0),
					Size = UDim2.fromOffset(24, 24),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
				})) :: any,
			label(scope, {
				Position = UDim2.fromOffset(34, 2),
				Size = UDim2.new(1, -34, 0, 0),
				Text = scope:Computed(function(use): string
					local args: { [string]: any } = {}
					local mark = Text.get(use, "format.decimal")
					local given: { [string]: any } = row.args or {}
					for name, value in given do
						if type(value) == "number" and value ~= math.floor(value) then
							args[name] = (string.gsub(tostring(value), "%.", mark))
						else
							args[name] = value
						end
					end
					return Text.get(use, `vip.benefit.{row.key}`, args)
				end),
			}),
		},
	})
end

local function invoke(name: string)
	task.spawn(function()
		local ok, err, args = Net.Invoke(name)
		if ok then
			Sounds.play("success")
		else
			Sounds.play("error")
			Toast.push(Text.now(err or "error.internal", Cards.resolveArgs(args)), "error")
		end
	end)
end

function VipWindow.build(scope: Scope, props: Props?): Instance
	Net.Send("PremiumFunnel", "vip", "open") -- S131: the VIP funnel (Logic/ShopFunnel)
	local vip = State.Value({ "vip" })
	local vipState = State.Value({ "account", "vip" })
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local map = State.Value({ "character", "location", "map" })
	local touch = Device.Touch

	-- The clock (every second): texts and button states only.
	local now = scope:Value(Clock.now())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				now:set(Clock.now())
			end
		end
	end)

	local active = scope:Computed(function(use): boolean
		return branch(use(vip)).active == true
	end)
	local recallLeft = scope:Computed(function(use): number
		return Vip.recallLeft(use(vipState), use(now))
	end)
	local inCity = scope:Computed(function(use): boolean
		return use(map) == Config.StartingMap
	end)

	-- Header: star, title, status and the subscription button / the account note.
	local top = scope:New("Frame")({
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, 72),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Frame,
				Thickness = Theme.Stroke.Normal,
			}),
			ArtIcon(scope, {
				Key = UiArt.shop("vip"),
				Glyph = "★",
				GlyphColor = Theme.Paper.Heading,
				Position = UDim2.fromOffset(10, 8),
				Size = UDim2.fromOffset(56, 56),
				Corner = Theme.Corner.Small,
				Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(76, 8),
				Size = UDim2.new(1, -280, 0, 28),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "vip.title"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(76, 38),
				Size = UDim2.new(1, -280, 0, 26),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					if not use(active) then
						return Text.get(use, "vip.status.offer") -- what "Subscribe" buys, for how long
					end
					return VipWindow.statusText(use, branch(use(vip)))
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					if VipWindow.ending(branch(use(vip))) then
						return Theme.Paper.Warning -- AUD-sklep P5: ends without renewing
					end
					return if use(active) then Theme.Paper.Success else Theme.Paper.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			VipWindow.subscribeButton(scope, vip, {
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -10, 0.5, 0),
				Size = UDim2.fromOffset(190, 48),
			}),
			label(scope, {
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -10, 0.5, 0),
				Size = UDim2.fromOffset(190, 0),
				Text = Text.T(scope, "vip.manage"),
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
				Visible = scope:Computed(function(use): boolean
					return branch(use(vip)).sub == true
				end),
			}),
		},
	})

	-- Left column: benefits.
	local benefitRows: { any } = { header(scope, 0, "vip.benefits") }
	for i, row in Vip.BENEFITS do
		table.insert(benefitRows, benefitRow(scope, i, row))
	end
	-- AUD-sklep (audit vip P4): the value of a month in one line, for a player without VIP
	local valueLine = label(scope, {
		LayoutOrder = 99,
		Text = Text.T(scope, "vip.value", { n = Config.Vip.dailyShards * 30 }),
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = Theme.Paper.Heading,
		Visible = scope:Computed(function(use): boolean
			return not use(active)
		end),
	})
	table.insert(benefitRows, valueLine)
	-- 2026-10-21 (owner: too many detailed descriptions): one short line, what VIP never gives behind its "i"
	table.insert(benefitRows, Cards.note(scope, 100, "vip.noPower", "vip.noPower.info"))

	-- Right column: today.
	local recallButton = Button(scope, {
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, 48),
		Variant = "secondary",
		TextSize = Theme.TextSize.Small,
		Visible = active,
		Disabled = scope:Computed(function(use): boolean
			return use(recallLeft) > 0 or use(inCity)
		end),
		Text = scope:Computed(function(use): string
			local left = use(recallLeft)
			if left > 0 then
				return Text.get(use, "vip.recall.wait", { time = Time.format(left) })
			end
			return Text.get(use, "vip.recall")
		end),
		OnClick = function()
			invoke("VipRecall")
		end,
	})
	-- UI review 2: today's lines say nothing to a player without VIP
	local today = panel(scope, 2, {
		header(scope, 1, "vip.today"),
		label(scope, {
			LayoutOrder = 2,
			Text = scope:Computed(function(use): string
				local done = use(active) and not Vip.dailyDue(use(vipState), use(now))
				return Text.get(use, if done then "vip.today.shards" else "vip.today.shardsSoon")
			end),
		}),
		label(scope, {
			LayoutOrder = 3,
			Text = scope:Computed(function(use): string
				local n = if use(active) then Vip.respawnLeft(use(vipState), use(now)) else 0
				return Text.get(use, "vip.today.respawn", { n = n })
			end),
		}),
		recallButton,
		label(scope, {
			LayoutOrder = 5,
			Text = Text.T(scope, "vip.error.inCity"),
			TextColor3 = Theme.Paper.TextMuted,
			Visible = scope:Computed(function(use): boolean
				return use(active) and use(inCity) and use(recallLeft) <= 0
			end),
		}),
	}, active)

	-- Right column: the cosmetic of the month and the VIP cosmetics owned.
	local monthKey = scope:Computed(function(use): string
		return Time.monthKey(use(now))
	end)
	local monthDef = scope:Computed(function(use): Cosmetics.Def?
		local id = Vip.monthCosmetic(use(monthKey))
		return if id then Cosmetics.get(id) else nil
	end)
	local month = panel(scope, 3, {
		header(scope, 1, "vip.month"),
		scope:New("Frame")({
			LayoutOrder = 2,
			Size = UDim2.new(1, 0, 0, 64),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("TextLabel")({
					Size = UDim2.fromOffset(56, 56),
					BackgroundColor3 = scope:Computed(function(use): Color3
						local def = use(monthDef)
						return if def then Theme.tint(def.color) else Theme.Paper.Surface
					end),
					Text = "",
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						ArtIcon(scope, {
							Key = scope:Computed(function(use): string?
								local def = use(monthDef)
								return if def then DyeLook.art(use, def) else UiArt.hudIcon("gift")
							end),
							Glyph = scope:Computed(function(use): string
								local def = use(monthDef)
								return if def then def.icon else "❖"
							end),
							GlyphColor = Theme.Plain,
							GlyphStroke = 0.4,
							Size = UDim2.fromScale(1, 1),
							Corner = Theme.Corner.Small,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
						}),
					},
				}),
				label(scope, {
					Position = UDim2.fromOffset(66, 0),
					Size = UDim2.new(1, -66, 0, 0),
					Text = scope:Computed(function(use): string
						local def = use(monthDef)
						if not def then
							return Text.get(use, "vip.month.none")
						end
						local name = Text.get(use, def.nameKey)
						local kind = Text.get(use, `wardrobe.kind.{def.kind}`)
						local mine = branch(use(owned) :: any) :: any
						local state = if mine[def.id] == true then "vip.month.owned" else "vip.month.next"
						return `<b>{name}</b> · {kind}\n{Text.get(use, state)}`
					end),
					RichText = true,
				}),
			},
		}),
		label(scope, {
			LayoutOrder = 3,
			Visible = scope:Computed(function(use): boolean
				local mine = branch(use(owned) :: any) :: any
				for _, def in Cosmetics.list do
					if def.obtain and def.obtain.vipMonth and mine[def.id] == true then
						return true
					end
				end
				return false
			end),
			Text = Text.T(scope, "vip.month.collection"),
			TextColor3 = Theme.Paper.TextMuted,
		}),
		scope:New("Frame")({
			LayoutOrder = 4,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIGridLayout")({
					CellSize = UDim2.fromOffset(44, 44),
					CellPadding = UDim2.fromOffset(6, 6),
					SortOrder = Enum.SortOrder.LayoutOrder,
				}),
				scope:Computed(function(use, s: Scope): { Instance }
					local mine = branch(use(owned) :: any) :: any
					local tiles: { Instance } = {}
					for _, def in Cosmetics.list do
						local key = def.obtain and def.obtain.vipMonth
						if key and mine[def.id] == true then
							local tile = s:New("TextLabel")({
								LayoutOrder = tonumber(key) or 0,
								BackgroundColor3 = Theme.tint(def.color),
								Text = "",
								[Children] = {
									s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
									ArtIcon(s, {
										Key = DyeLook.art(use, def),
										Glyph = def.icon,
										GlyphColor = Theme.Plain,
										GlyphStroke = 0.4,
										Size = UDim2.fromScale(1, 1),
										Corner = Theme.Corner.Small,
										Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
									}),
								},
							}) :: GuiObject
							local year, m = Time.monthLabel(key)
							Tooltip.attach(
								s,
								tile,
								s:Computed(function(u): string
									local when = if year and m then string.format("%02d.%04d", m, year) else key
									return `{Text.get(u, def.nameKey)} · {Text.get(u, "wardrobe.obtain.vip", {
										month = when,
									})}`
								end)
							)
							table.insert(tiles, tile)
						end
					end
					return tiles
				end) :: any,
			},
		}),
		Button(scope, {
			LayoutOrder = 5,
			Size = UDim2.new(1, 0, 0, 44),
			Variant = "secondary",
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, "window.wardrobe.title"),
			Visible = props ~= nil and props.OpenWardrobe ~= nil,
			OnClick = function()
				if props and props.OpenWardrobe then
					props.OpenWardrobe()
				end
			end,
		}),
	})

	local function column(order: number, children: { any }): Instance
		local list: { any } = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 10) }),
		}
		for _, child in children do
			table.insert(list, child)
		end
		return scope:New("Frame")({
			LayoutOrder = order,
			BackgroundTransparency = 1,
			AutomaticSize = Enum.AutomaticSize.Y,
			Size = scope:Computed(function(use): UDim2
				return if use(touch) then UDim2.fromScale(1, 0) else UDim2.new(0.5, -6, 0, 0)
			end),
			[Children] = list :: any,
		})
	end

	local columns = scope:New("Frame")({
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(touch) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
				end),
				Padding = UDim.new(0, 12),
			}),
			column(1, { panel(scope, 1, benefitRows) }),
			column(2, { today, month }),
		},
	})

	return scope:New("ScrollingFrame")({
		Name = "VipWindow",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		[Children] = {
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 4),
				PaddingBottom = UDim.new(0, 12),
				PaddingLeft = UDim.new(0, 4),
				PaddingRight = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 12) }),
			top,
			columns,
		},
	})
end

return VipWindow
