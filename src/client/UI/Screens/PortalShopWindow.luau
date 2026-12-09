--!strict
-- S160k (owner 2026-10-21): the Portal Master's shop (Data/PortalShop). The Dragon Currency on top, then every teleport
-- stone of the game with its icon, name, how many the character carries and its buttons. Logic/PortalShop.canBuy (the
-- server's own rule) says why a button is off. Buying works only at the Portal Master (the window opens from his
-- dialog and closes when the player walks away).
-- 2026-10-21 (owner: too many detailed descriptions): one short line on top (the rules behind its "i"); where the
-- stone leads is behind the "i" after its name.
-- Owner 2026-12-08 (POPRAWKI1 #6): three ways to buy, each its own button: for gold and for Dragon Shards (the price of
-- one on the button; a click asks how many, the player types it, the total follows the typing), and for good for
-- shards (asks first). No free copy for another character any more ("Take your copy" is gone): an everlasting stone
-- moves to another character through the deposit.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Data = require(ReplicatedStorage.Shared.Data.PortalShop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local PortalShop = require(ReplicatedStorage.Shared.Logic.PortalShop)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	ShowModal: (spec: Modal.Spec) -> (),
}

local ICON = 48
local INTRO = 24 -- the one-line intro under the balance

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

local function label(s: Scope, order: number, text: string, size: number, color: Color3, font: Font?): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		RichText = true,
		TextWrapped = true,
		Text = text,
		FontFace = font or Theme.Fonts.Body,
		TextSize = size,
		TextColor3 = color,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

local function PortalShopWindow(scope: Scope, props: Props): Fusion.Child
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local inventory = State.Value({ "character", "inventory" })
	local busy = scope:Value(false)

	local function wallet(): PortalShop.Wallet
		return { dragonShards = Fusion.peek(shards) or 0, gold = Fusion.peek(gold) or 0 }
	end

	local function send(entry: Data.Entry, mode: string, n: number, name: string): (boolean, string?)
		busy:set(true)
		local ok, err = Net.Invoke("PortalShopBuy", entry.itemId, mode, n)
		busy:set(false)
		if ok then
			Sounds.play("levelUp")
			local key = if mode == "perm" then "portalshop.boughtPerm" else "portalshop.bought"
			Toast.push(Text.now(key, { name = name, n = n }), "success")
			return true, nil
		end
		Sounds.play("error")
		return false, Text.now(err or "error.internal")
	end

	local function buy(entry: Data.Entry, mode: string, name: string)
		if Fusion.peek(busy) or Fusion.peek(props.NpcId) ~= Data.NPC then
			return
		end
		if mode == "perm" then
			props.ShowModal({
				Title = Text.now("portalshop.permTitle"),
				Message = Text.now("portalshop.permConfirm", { name = name, price = entry.perm }),
				ConfirmText = Text.now("portalshop.buyPerm"),
				CancelText = Text.now("common.cancel"),
				OnConfirm = function(): (boolean, string?)
					return send(entry, mode, 1, name)
				end,
			})
			return
		end
		-- the amount: typed by the player, the total under the title follows the typing
		local amount = scope:Value(1)
		local key = if mode == "gold" then "portalshop.amountGold" else "portalshop.amountShards"
		props.ShowModal({
			Title = Text.now("portalshop.amountTitle"),
			Message = scope:Computed(function(use): string
				local n = use(amount)
				return Text.get(use, key, { name = name, n = n, price = PortalShop.price(entry, mode, n) or 0 })
			end),
			ConfirmText = Text.now("shop.buy"),
			CancelText = Text.now("common.cancel"),
			Input = {
				Initial = "1",
				Placeholder = Text.now("portalshop.amountHint", { max = Data.MAX_PIECES }),
				MaxLength = 3,
				OnChange = function(text: string)
					amount:set(PortalShop.amount(text))
				end,
			},
			OnConfirm = function(text: string): (boolean, string?)
				local n = PortalShop.amount(text)
				local ok, err = PortalShop.canBuy(entry, mode, n, wallet())
				if not ok then
					Sounds.play("error")
					return false, Text.now(err or "error.internal")
				end
				return send(entry, mode, n, name)
			end,
		})
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local purse = { dragonShards = use(shards) or 0, gold = use(gold) or 0 }
		local inv = use(inventory)
		local here = use(props.NpcId) == Data.NPC
		local locked = use(busy) or not here
		local out: { Instance } = {}
		if not here then
			table.insert(
				out,
				label(s, 0, Text.get(use, "portalshop.atMaster"), Theme.TextSize.Small, Theme.Paper.Warning)
			)
		end
		-- owner 2026-10-22 (Studio: "10 szt. · 100 ◆" wrapped, the ◆ alone on a second line): wide enough for the
		-- longest label ("600 złota / szt.", "Na stałe 700 ◆") in Small with the button's padding, at every scale
		-- (tests/uifit.spec); three of them (540 px) fit the 720 px window on every device
		local buttonWidth = 176
		for order, entry in Data.list do
			local def = Items.get(entry.itemId)
			local name = ItemText.get(use, entry.itemId)
			local permName = ItemText.get(use, entry.permId)
			local notes = {
				Text.get(use, "portalshop.carry", { n = count(inv, entry.itemId) + count(inv, entry.permId) }),
			}
			-- (one stone's price: the cheapest purchase of a mode is one stone)
			local function priceButton(layout: number, mode: string, textKey: string, variant: string): Instance
				local ok = PortalShop.canBuy(entry, mode, 1, purse)
				return Button(s, {
					LayoutOrder = layout,
					Size = UDim2.fromOffset(buttonWidth, Theme.Size.MinTouch),
					Variant = variant :: any,
					Disabled = not ok or locked,
					Text = Text.get(use, textKey, { price = PortalShop.price(entry, mode, 1) or 0 }),
					TextSize = Theme.TextSize.Small,
					OnClick = function()
						buy(entry, mode, if mode == "perm" then permName else name)
					end,
				})
			end
			table.insert(
				out,
				s:New("Frame")({
					LayoutOrder = order,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundColor3 = Theme.Paper.Surface,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, 8),
							PaddingRight = UDim.new(0, 8),
							PaddingTop = UDim.new(0, 6),
							PaddingBottom = UDim.new(0, 6),
						}),
						s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
						-- icon, name and notes
						s:New("Frame")({
							LayoutOrder = 1,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									SortOrder = Enum.SortOrder.LayoutOrder,
									VerticalAlignment = Enum.VerticalAlignment.Center,
									Padding = UDim.new(0, 8),
								}),
								ItemIcon(s, { Def = def, Size = UDim2.fromOffset(ICON, ICON), LayoutOrder = 1 }),
								s:New("Frame")({
									LayoutOrder = 2,
									Size = UDim2.new(1, -(ICON + 8), 0, 0),
									AutomaticSize = Enum.AutomaticSize.Y,
									BackgroundTransparency = 1,
									[Children] = {
										s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
										-- the name and its "i" (where the stone leads)
										s:New("Frame")({
											LayoutOrder = 1,
											Size = UDim2.fromScale(1, 0),
											AutomaticSize = Enum.AutomaticSize.Y,
											BackgroundTransparency = 1,
											[Children] = {
												s:New("UIListLayout")({
													FillDirection = Enum.FillDirection.Horizontal,
													VerticalAlignment = Enum.VerticalAlignment.Center,
													SortOrder = Enum.SortOrder.LayoutOrder,
													Padding = UDim.new(0, 6),
												}),
												s:New("TextLabel")({
													LayoutOrder = 1,
													Size = UDim2.new(),
													AutomaticSize = Enum.AutomaticSize.XY,
													BackgroundTransparency = 1,
													TextWrapped = true,
													Text = name,
													FontFace = Theme.Fonts.BodyBold,
													TextSize = Theme.TextSize.Body,
													TextColor3 = Theme.Paper.Text,
													TextXAlignment = Enum.TextXAlignment.Left,
													[Children] = s:New("UIFlexItem")({
														FlexMode = Enum.UIFlexMode.Shrink,
													}),
												}),
												InfoTip.new(s, {
													Text = Text.get(use, `item.{entry.itemId}.desc`),
													LayoutOrder = 2,
												}),
											},
										}),
										label(
											s,
											2,
											table.concat(notes, " · "),
											Theme.TextSize.Small,
											Theme.Paper.TextMuted
										),
									},
								}),
							},
						}),
						-- buttons: gold, shards, forever
						s:New("Frame")({
							LayoutOrder = 2,
							Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									SortOrder = Enum.SortOrder.LayoutOrder,
									HorizontalAlignment = Enum.HorizontalAlignment.Right,
									VerticalAlignment = Enum.VerticalAlignment.Center,
									Padding = UDim.new(0, 6),
								}),
								priceButton(1, "gold", "portalshop.buyGold", "secondary"),
								priceButton(2, "piece", "portalshop.buyShards", "secondary"),
								priceButton(3, "perm", "portalshop.perm", "primary"),
							},
						}),
					},
				})
			)
		end
		return out
	end)

	return {
		scope:New("Frame")({
			Size = UDim2.new(1, 0, 0, 28),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				CurrencyIcon(scope, { Currency = "dragon", Size = UDim2.fromOffset(22, 22), LayoutOrder = 1 }),
				scope:New("TextLabel")({
					LayoutOrder = 2,
					Size = UDim2.fromOffset(0, 28),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return Text.get(use, "portalshop.balance", { n = use(shards) or 0 })
					end),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
				}),
			},
		}),
		-- one short line, the rules of the pieces and the everlasting stone behind its "i"
		scope:New("Frame")({
			Position = UDim2.fromOffset(0, 32),
			Size = UDim2.new(1, 0, 0, INTRO),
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
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = Text.T(scope, "portalshop.intro.short"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
				}),
				InfoTip.new(scope, { Text = Text.T(scope, "portalshop.intro"), LayoutOrder = 2 }),
			},
		}),
		scope:New("ScrollingFrame")({
			Position = UDim2.fromOffset(0, 32 + INTRO + 4),
			Size = UDim2.new(1, 0, 1, -(32 + INTRO + 4)),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Paper.Rule,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 8),
					PaddingBottom = UDim.new(0, 8),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				rows :: any,
			},
		}),
	}
end

return PortalShopWindow
