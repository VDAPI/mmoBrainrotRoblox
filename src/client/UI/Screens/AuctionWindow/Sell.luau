--!strict
-- Auction window, "Sell" tab: pick an unbound backpack item (click or tap), set the price and 24/48 h; the
-- deposit, the fee and what reaches the mail are computed live, with the average market price of the item.
-- 2026-10-21 (owner: too many detailed descriptions): the deposit and the fee share one line (what each means and the
-- VIP fee behind its "i"), the rules are one short line with the full text behind its "i".
-- Owner 2026-11-10 (UI plan L10): "Wystaw przedmiot" stays in sight. The form scrolls over the button pinned to the
-- bottom (Logic/GearLayout.auctionSell, from the view's measured size), so on a phone the button no longer sits under
-- the last line of a form taller than the window. Review 2026-11-10: the size comes without the window's opening
-- motion (UI/ViewSize), so the button no longer slides while the window opens. Adoption stage (UI package D after C,
-- 2026-11-10): the button stands in the window's Footer under the form (the view gives it to AuctionWindow), and the
-- form takes the body's whole height.
-- Auction v2 (2026-12-15, audit R01): P3 the price hint is the cheapest offer now and the average of the item's last
-- sales at its rarity (per piece), with "Wstaw" (that price for this stack) and "−1%", and a warning line when the price
-- is under Market.Auction.priceWarnLowPct % or over priceWarnHighPct % of the average; P7 listing asks first
-- ("<item> za <price> (<per piece>). Dostaniesz <payout>."), with the warning in its title.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Auction = require(ReplicatedStorage.Shared.Logic.Auction)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Market = require(ReplicatedStorage.Shared.Data.Market)
local Net = require(ReplicatedStorage.Shared.Net)
local SelectableSlot = require(script.Parent.Parent.Parent.Components.SelectableSlot)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local ViewSize = require(script.Parent.Parent.Parent.ViewSize)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local SLOT = 56
-- the view's size on PC (1080 x 700 under the window's tabs) until it is measured
local AREA_PC = { w = 1036, h = 494 } -- the body on PC (1080 x 700, under the tabs, above the footer)

local function Sell(scope: Scope, showModal: (spec: any) -> ()): { View: Instance, Footer: Fusion.Child }
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	-- S121: VIP lists more and pays a lower fee (the server fixes it on the listing)
	local vip = State.Value({ "vip", "active" })
	local function feePct(use: Fusion.Use): number
		return Auction.feePctFor(use(vip) == true)
	end
	local function pctText(use: Fusion.Use, pct: number): string
		if pct == math.floor(pct) then
			return tostring(pct)
		end
		return (string.gsub(tostring(pct), "%.", Text.get(use, "format.decimal")))
	end
	-- a price per piece: whole above 100, one decimal under it
	local function unitGold(use: Fusion.Use, unit: number): string
		if unit >= 100 or unit == math.floor(unit) then
			return Format.number(unit)
		end
		return (string.gsub(string.format("%.1f", unit), "%.", Text.get(use, "format.decimal")))
	end
	local selected = scope:Value(nil :: string?)
	local priceText = scope:Value("")
	local hours = scope:Value(Market.Auction.durations[1])
	-- P3: { average?, lowest? } unit prices of the picked item at its rarity
	local priceInfo = scope:Value(nil :: { average: number?, lowest: number? }?)
	local busy = scope:Value(false)

	local item = scope:Computed(function(use): any
		local key = use(selected)
		local inv = use(inventory)
		return if key and type(inv) == "table" then inv[key] else nil
	end)
	local price = scope:Computed(function(use): number?
		local n = tonumber(use(priceText))
		return if n and Auction.validPrice(n) then n else nil
	end)

	local function pick(key: string)
		selected:set(if Fusion.peek(selected) == key then nil else key)
		priceInfo:set(nil)
		local current = Fusion.peek(item)
		if current then
			task.spawn(function()
				local ok, value = Net.Invoke("AuctionPrice", current.id, current.rarity)
				if ok and type(value) == "table" and Fusion.peek(item) == current then
					priceInfo:set(value)
				end
			end)
		end
	end

	local slots = scope:Computed(function(use, s: Scope): { Instance }
		local inv = use(inventory)
		local list = {}
		if type(inv) ~= "table" then
			return list
		end
		local keys = {}
		for key, entry in inv do
			if not entry.bound then
				table.insert(keys, key)
			end
		end
		table.sort(keys, function(a, b)
			return (tonumber(a) or 0) < (tonumber(b) or 0)
		end)
		for i, key in keys do
			table.insert(
				list,
				SelectableSlot(s, {
					Id = `auc:{key}`,
					Item = inv[key],
					Size = SLOT,
					LayoutOrder = i,
					Selected = s:Computed(function(use2): boolean
						return use2(selected) == key
					end),
					OnToggle = function()
						pick(key)
					end,
				})
			)
		end
		return list
	end)

	local function line(order: number, text: Fusion.UsedAs<string>, color: Color3?): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Body,
			TextColor3 = color or Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		})
	end

	-- 2026-10-21: a line like `line` with an "i" right after it holding the longer text.
	local function infoLine(
		order: number,
		text: Fusion.UsedAs<string>,
		info: Fusion.UsedAs<string>,
		color: Color3?,
		size: number?,
		infoVisible: Fusion.UsedAs<boolean>?
	): Instance
		return scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				scope:New("TextLabel")({
					LayoutOrder = 1,
					-- measured (UI/TextMeasure): AutomaticSize rounded it a pixel short under the UI scale ("…")
					Size = scope:Computed(function(use): UDim2
						local width =
							TextMeasure.width(use, use(text), Theme.Fonts.BodyMedium, size or Theme.TextSize.Body)
						return UDim2.new(0, width, 1, 0)
					end),
					BackgroundTransparency = 1,
					Text = text,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = size or Theme.TextSize.Body,
					TextColor3 = color or Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
				}),
				InfoTip.new(scope, { Text = info, LayoutOrder = 2, Visible = infoVisible }),
			},
		})
	end

	-- P3/P7: the unit price against the average as a whole percent, and the warning kind
	local function warning(p: number?, current: any, data: { average: number?, lowest: number? }?): (string?, number)
		local avg = if data then data.average else nil
		if not p or not current or not avg then
			return nil, 0
		end
		local n = current.n or 1
		return Auction.priceWarning(p, n, avg), math.floor(Auction.unitPrice(p, n) / avg * 100 + 0.5)
	end

	local function list(key: string, p: number): (boolean, string?)
		busy:set(true)
		local ok, err = Net.Invoke("AuctionList", tonumber(key), p, Fusion.peek(hours))
		busy:set(false)
		if not ok then
			return false, Text.now(err or "error.internal")
		end
		Sounds.play("buy")
		Toast.push(Text.now("auction.listed"), "success")
		selected:set(nil)
		priceText:set("")
		return true, nil
	end

	local function submit()
		local key = Fusion.peek(selected)
		local p = Fusion.peek(price)
		local current = Fusion.peek(item)
		if not key or not p or not current then
			Sounds.play("error")
			Toast.push(Text.now(if key then "auction.error.price" else "auction.error.noItem"), "error")
			return
		end
		-- P7: one short question first; a price far from the average says so in the title
		local n = current.n or 1
		local warn, pct = warning(p, current, Fusion.peek(priceInfo))
		local name = ItemText.name(current.id, current.up, current.el)
		local payout = Auction.payout(p, Auction.deposit(p), Auction.feePctFor(Fusion.peek(vip) == true))
		showModal({
			Title = if warn
				then Text.now("auction.sell.confirm.warnTitle", { pct = pct })
				else Text.now("auction.sell.confirm.title"),
			Message = Text.now("auction.sell.confirm", {
				item = if n > 1 then `{name} x{n}` else name,
				price = Format.number(p),
				unit = if n > 1
					then Text.now("auction.sell.confirm.unit", {
						price = Format.number(math.floor(Auction.unitPrice(p, n) + 0.5)),
					})
					else "",
				payout = Format.number(payout),
			}),
			Variant = if warn then "danger" else "primary",
			ConfirmText = Text.now("auction.sell.confirm.yes"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				return list(key, p)
			end,
		})
	end

	-- P3: "Wstaw" puts the cheapest unit price now (else the average) times the stack into the field, "−1%" a percent
	-- under it
	local function suggested(): number?
		local current = Fusion.peek(item)
		local data = Fusion.peek(priceInfo)
		local unit = if data then data.lowest or data.average else nil
		if not current or not unit then
			return nil
		end
		return unit * (current.n or 1)
	end
	local function usePrice(mul: number)
		local base = suggested()
		if base then
			priceText:set(tostring(math.max(Market.Auction.minPrice, math.floor(base * mul + 0.5))))
		end
	end
	local hintButtons = scope:New("Frame")({
		LayoutOrder = 9,
		Size = UDim2.new(1, 0, 0, 44),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			local data = use(priceInfo)
			return use(item) ~= nil and data ~= nil and (data.lowest ~= nil or data.average ~= nil)
		end),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 8),
			}),
			Button(scope, {
				LayoutOrder = 1,
				Size = UDim2.new(0.5, -4, 0, 44),
				Text = Text.T(scope, "auction.sell.use"),
				OnClick = function()
					usePrice(1)
				end,
			}),
			Button(scope, {
				LayoutOrder = 2,
				Size = UDim2.new(0.5, -4, 0, 44),
				Text = Text.T(scope, "auction.sell.under"),
				OnClick = function()
					usePrice(0.99)
				end,
			}),
		},
	})

	local durationButtons = {}
	for i, h in Market.Auction.durations do
		table.insert(
			durationButtons,
			Button(scope, {
				LayoutOrder = i,
				Size = UDim2.new(0.5, -4, 0, 44),
				Variant = scope:Computed(function(use): any
					return if use(hours) == h then "primary" else "secondary"
				end),
				Text = Text.T(scope, "auction.hours", { hours = h }),
				OnClick = function()
					hours:set(h)
				end,
			})
		)
	end

	-- the items and the form (GearLayout.auctionSell) from the view's own size; the button in the footer
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.AuctionSell
		return GearLayout.auctionSell(use(view.size) or AREA_PC)
	end)
	local function place(pick: (GearLayout.AuctionSell) -> GearLayout.Rect): (any, any)
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return UDim2.fromOffset(r.left, r.top)
		end),
			scope:Computed(function(use): UDim2
				local r = pick(use(layout))
				return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
			end)
	end
	local itemsAt, itemsSize = place(function(l)
		return l.items
	end)
	local formAt, formSize = place(function(l)
		return l.form
	end)
	local _, buttonSize = place(function(l)
		return l.button
	end)

	local root = scope:New("Frame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			scope:New("ScrollingFrame")({
				Position = itemsAt,
				Size = itemsSize,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.fromOffset(SLOT, SLOT),
						CellPadding = UDim2.fromOffset(5, 5),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					scope:New("UIPadding")({ PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 2) }),
					slots :: any,
				},
			}),
			-- the form scrolls; "Wystaw przedmiot" stands in the window's footer under it
			scope:New("ScrollingFrame")({
				Name = "Form",
				Position = formAt,
				Size = formSize,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					scope:New("UIPadding")({ PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 2) }),
					infoLine(
						1,
						scope:Computed(function(use): string
							local current = use(item)
							if not current then
								return Text.get(use, "auction.sell.pick")
							end
							local name = ItemText.get(use, current.id, current.up, current.el)
							return if current.n > 1 then `{name} x{current.n}` else name
						end),
						Text.T(scope, "auction.sell.pick.info"),
						Theme.Paper.Heading,
						nil,
						scope:Computed(function(use): boolean
							return use(item) == nil
						end)
					),
					TextInput(scope, {
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 48),
						Text = priceText,
						MaxLength = 10,
						Placeholder = Text.T(scope, "auction.sell.price"),
					}),
					scope:New("Frame")({
						LayoutOrder = 3,
						Size = UDim2.new(1, 0, 0, 44),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 8),
							}),
							durationButtons :: any,
						},
					}),
					-- the deposit and the fee in one line; the full lines (and the VIP fee) behind the "i"
					infoLine(
						4,
						scope:Computed(function(use): string
							local p = use(price)
							local pct = feePct(use)
							return Text.get(use, "auction.sell.costs", {
								deposit = if p then Format.number(Auction.deposit(p)) else "-",
								pct = pctText(use, pct),
								fee = if p then Format.number(Auction.fee(p, pct)) else "-",
							})
						end),
						scope:Computed(function(use): string
							local p = use(price)
							local pct = feePct(use)
							local lines = {
								Text.get(use, "auction.sell.deposit", {
									gold = if p then Format.number(Auction.deposit(p)) else "-",
								}),
								Text.get(use, "auction.sell.fee", {
									pct = pctText(use, pct),
									gold = if p then Format.number(Auction.fee(p, pct)) else "-",
								}),
							}
							if use(vip) == true then
								table.insert(lines, Text.get(use, "auction.sell.vip"))
							end
							return table.concat(lines, "\n")
						end),
						Theme.Paper.TextMuted
					),
					line(
						6,
						scope:Computed(function(use): string
							local p = use(price)
							return Text.get(use, "auction.sell.payout", {
								gold = if p
									then Format.number(Auction.payout(p, Auction.deposit(p), feePct(use)))
									else "-",
							})
						end),
						Theme.Paper.Success
					),
					-- P3: the cheapest offer now and the average at this rarity (per piece), then "Wstaw" / "−1%"
					line(
						7,
						scope:Computed(function(use): string
							local data = use(priceInfo)
							if not use(item) or not data then
								return ""
							end
							if not data.lowest then
								return Text.get(use, "auction.sell.noLowest")
							end
							return Text.get(use, "auction.sell.lowest", { gold = unitGold(use, data.lowest) })
						end),
						Theme.Paper.Link
					),
					line(
						8,
						scope:Computed(function(use): string
							local data = use(priceInfo)
							if not use(item) or not data then
								return ""
							end
							if not data.average then
								return Text.get(use, "auction.sell.noAverage")
							end
							return Text.get(use, "auction.sell.averageRarity", { gold = unitGold(use, data.average) })
						end),
						Theme.Paper.Link
					),
					hintButtons,
					line(
						10,
						scope:Computed(function(use): string
							local warn, pct = warning(use(price), use(item), use(priceInfo))
							return if warn then Text.get(use, `auction.sell.warn.{warn}`, { pct = pct }) else ""
						end),
						Theme.Paper.Danger
					),
					line(
						11,
						scope:Computed(function(use): string
							local p = use(price)
							if p and (use(gold) or 0) < Auction.deposit(p) then
								return Text.get(use, "auction.error.deposit")
							end
							return ""
						end),
						Theme.Paper.Danger
					),
					infoLine(
						12,
						scope:Computed(function(use): string
							return Text.get(use, "auction.sell.rules.short", {
								max = Auction.maxListingsFor(use(vip) == true),
								deposit = Market.Auction.depositPct,
								fee = pctText(use, feePct(use)),
							})
						end),
						scope:Computed(function(use): string
							return Text.get(use, "auction.sell.rules", {
								max = Auction.maxListingsFor(use(vip) == true),
								deposit = Market.Auction.depositPct,
								fee = pctText(use, feePct(use)),
							})
						end),
						Theme.Paper.TextMuted,
						Theme.TextSize.Small
					),
				},
			}),
		},
	})
	view.watch(root)
	return {
		View = root,
		Footer = Button(scope, {
			Size = buttonSize,
			Variant = "primary",
			Text = Text.T(scope, "auction.sell.button"),
			Disabled = scope:Computed(function(use): boolean
				return use(busy) or use(item) == nil or use(price) == nil
			end),
			OnClick = submit,
		}),
	}
end

return Sell
