--!strict
-- The Master Angler's orders board (owner 2026-12-16, round lowienie-R02 card lowienie.zamowienia v2, the cork board
-- of art/zespol/lowienie/zamowienia/): a slate plate on the left (the master, "Nowe za", handed in today, the free
-- swap) and the day's three orders pinned as paper notes (a phone: three rows under a small plate). A note: who orders
-- and where, the item, how many and from which spot, the progress counted from the backpack (boxes up to 5, a bar
-- above), the reward (gold, essence dust) and "Oddaj" (greyed with "3/5" until complete); "⇄" swaps it while a free
-- swap is left; a handed-in note fades under the stamp. Logic/FishOrders is the rule book, AnglerService the server.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AtlasData = require(ReplicatedStorage.Shared.Data.FishAtlas)
local Button = require(script.Parent.Parent.Components.Button)
local FishOrders = require(ReplicatedStorage.Shared.Logic.FishOrders)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	Visible: Fusion.UsedAs<boolean>,
	Busy: Fusion.Value<boolean>,
}

local CORK = Theme.FishBoard.Cork
local PAPER = Theme.FishBoard.Paper
local INK = Theme.FishBoard.Ink
local INK_MUTED = Theme.FishBoard.InkMuted
local STAMP = Theme.FishBoard.Stamp
local SLATE = Theme.FishBoard.Slate
local BOXES = 5

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

local function AnglerOrders(scope: Scope, props: Props): Instance
	local inventory = State.Value({ "character", "inventory" })
	local angler = State.Value({ "character", "angler" })
	local compact = PhoneLayout.Compact
	local clock = scope:Value(os.time())
	task.spawn(function()
		while true do
			task.wait(30)
			clock:set(os.time())
		end
	end)

	local state = scope:Computed(function(use): FishOrders.State?
		local a = use(angler)
		return a and a.orders
	end)
	local function have(use: Fusion.Use): (id: string) -> number
		local inv = use(inventory)
		return function(id: string): number
			return count(inv, id)
		end
	end

	-- ask the server for today's orders whenever the board opens
	local function refresh()
		local npcId = Fusion.peek(props.NpcId)
		if npcId then
			task.spawn(function()
				Net.Invoke("AnglerOrders", npcId)
			end)
		end
	end
	scope:Observer(props.Visible):onChange(function()
		if Fusion.peek(props.Visible) then
			refresh()
		end
	end)
	if Fusion.peek(props.Visible) then
		refresh()
	end

	local function call(remote: string, index: number, okKey: string?)
		if Fusion.peek(props.Busy) then
			return
		end
		local npcId = Fusion.peek(props.NpcId)
		if not npcId then
			return
		end
		props.Busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke(remote, npcId, index)
			props.Busy:set(false)
			if ok then
				Sounds.play("craft")
				if okKey then
					Toast.push(Text.now(okKey), "success")
				end
			else
				NetCall.fail(err)
			end
		end)
	end

	local function note(index: number): Instance
		local order = scope:Computed(function(use): FishOrders.Order?
			local s = use(state)
			return s and s.list[index]
		end)
		local got = scope:Computed(function(use): number
			local o = use(order)
			return if o then math.min(o.n, have(use)(o.item)) else 0
		end)
		local done = scope:Computed(function(use): boolean
			local o = use(order)
			return o ~= nil and o.done == true
		end)
		local ready = scope:Computed(function(use): boolean
			local o = use(order)
			return o ~= nil and not o.done and use(got) >= o.n
		end)
		local function line(props2: { [string]: any }): Instance
			return scope:New("TextLabel")({
				LayoutOrder = props2.order,
				Size = UDim2.new(1, 0, 0, props2.h or 22),
				BackgroundTransparency = 1,
				Text = props2.text,
				RichText = props2.rich,
				FontFace = props2.font or Theme.Fonts.BodyBold,
				TextSize = props2.size or Theme.TextSize.Caption,
				TextColor3 = props2.color or INK,
				TextXAlignment = props2.align or Enum.TextXAlignment.Center,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		end
		local boxes = {}
		for b = 1, BOXES do
			table.insert(
				boxes,
				scope:New("TextLabel")({
					LayoutOrder = b,
					Size = UDim2.fromOffset(22, 22),
					BackgroundColor3 = PAPER,
					Visible = scope:Computed(function(use): boolean
						local o = use(order)
						return o ~= nil and o.n <= BOXES and b <= o.n
					end),
					Text = scope:Computed(function(use): string
						return if b <= use(got) then "✓" else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = STAMP,
					[Children] = scope:New("UIStroke")({ Color = INK, Thickness = 2 }),
				})
			)
		end
		return scope:New("Frame")({
			LayoutOrder = index,
			Size = scope:Computed(function(use): UDim2
				return if use(compact) then UDim2.new(1, 0, 0, 66) else UDim2.new(1 / 3, -14, 1, 0)
			end),
			BackgroundColor3 = PAPER,
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(done) then 0.35 else 0
			end),
			Visible = scope:Computed(function(use): boolean
				return use(order) ~= nil
			end),
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				scope:New("UIStroke")({
					Color = scope:Computed(function(use): Color3
						return if use(ready) then Theme.Brass.Bright else INK_MUTED
					end),
					Thickness = scope:Computed(function(use): number
						return if use(ready) then 3 else 1
					end),
				}),
				-- the pin
				scope:New("Frame")({
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0),
					Size = UDim2.fromOffset(14, 14),
					BackgroundColor3 = Theme.Brass.Light,
					Visible = scope:Computed(function(use): boolean
						return not use(compact)
					end),
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				-- the swap
				LeadIcon(
					scope,
					Button(scope, {
						Text = "",
						Variant = "ghost",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -6, 0, 6),
						Size = UDim2.fromOffset(44, 44),
						Visible = scope:Computed(function(use): boolean
							return not use(done) and FishOrders.swapsLeft(use(state)) > 0
						end),
						Disabled = props.Busy,
						OnClick = function()
							call("AnglerOrderSwap", index, nil)
						end,
					}),
					{ Key = UiArt.hudIcon("swap"), Glyph = "⇄", Side = 26 }
				),
				scope:New("Frame")({
					Position = scope:Computed(function(use): UDim2
						return if use(compact) then UDim2.fromOffset(10, 4) else UDim2.fromOffset(12, 16)
					end),
					Size = scope:Computed(function(use): UDim2
						return if use(compact) then UDim2.new(1, -230, 1, -8) else UDim2.new(1, -24, 1, -76)
					end),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 2),
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
						}),
						line({
							order = 1,
							align = Enum.TextXAlignment.Left,
							color = INK_MUTED,
							text = scope:Computed(function(use): string
								local o = use(order)
								return if o
									then `{Text.get(use, `fishorder.who.{o.who}`)} · {Text.get(
										use,
										`fishorder.where.{o.who}`
									)}`
									else ""
							end),
						}),
						ItemIcon(scope, {
							LayoutOrder = 2,
							Visible = scope:Computed(function(use): boolean
								return not use(compact)
							end),
							Def = scope:Computed(function(use): Items.ItemDef?
								local o = use(order)
								return if o then Items.get(o.item) else nil
							end),
							Size = UDim2.fromOffset(72, 72),
						}),
						line({
							order = 3,
							h = 28,
							font = Theme.Fonts.Display,
							size = Theme.TextSize.Body,
							align = scope:Computed(function(use): Enum.TextXAlignment
								return if use(compact) then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
							end),
							text = scope:Computed(function(use): string
								local o = use(order)
								return if o then `{o.n} × {ItemText.get(use, o.item)}` else ""
							end),
						}),
						line({
							order = 4,
							color = INK_MUTED,
							font = Theme.Fonts.Body,
							align = scope:Computed(function(use): Enum.TextXAlignment
								return if use(compact) then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
							end),
							text = scope:Computed(function(use): string
								local o = use(order)
								if not o then
									return ""
								end
								local where = Text.get(use, `gather.fishing_{o.spot}`)
								if use(compact) then
									return `{where} · {use(got)}/{o.n} · {Text.get(use, "fishorder.reward", {
										gold = Format.number(o.gold),
										dust = o.dust,
									})}`
								end
								return where
							end),
						}),
						-- the progress: boxes up to 5, else a line "3/8"
						scope:New("Frame")({
							LayoutOrder = 5,
							Size = UDim2.new(1, 0, 0, 26),
							BackgroundTransparency = 1,
							Visible = scope:Computed(function(use): boolean
								return not use(compact)
							end),
							[Children] = {
								scope:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									HorizontalAlignment = Enum.HorizontalAlignment.Center,
									VerticalAlignment = Enum.VerticalAlignment.Center,
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, 6),
								}),
								boxes :: any,
							},
						}),
						line({
							order = 6,
							color = scope:Computed(function(use): Color3
								return if use(ready) or use(done) then STAMP else INK
							end),
							text = scope:Computed(function(use): string
								local o = use(order)
								if not o or use(compact) then
									return ""
								end
								if o.done then
									return Text.get(use, "fishorder.stamp")
								end
								return Text.get(use, "fishorder.inBag", { have = use(got), n = o.n })
							end),
						}),
						line({
							order = 7,
							align = Enum.TextXAlignment.Left,
							text = scope:Computed(function(use): string
								local o = use(order)
								if not o or use(compact) then
									return ""
								end
								return Text.get(
									use,
									"fishorder.reward",
									{ gold = Format.number(o.gold), dust = o.dust }
								)
							end),
						}),
					},
				}),
				Button(scope, {
					Text = scope:Computed(function(use): string
						local o = use(order)
						if o and o.done then
							return Text.get(use, "fishorder.stamp")
						end
						if use(ready) or not o then
							return Text.get(use, "fishorder.handIn")
						end
						return `{Text.get(use, "fishorder.handIn")}  {use(got)}/{o.n}`
					end),
					Variant = scope:Computed(function(use): Button.Variant
						return if use(ready) then "primary" else "secondary"
					end) :: any,
					Disabled = scope:Computed(function(use): boolean
						return not use(ready) or use(props.Busy)
					end),
					AnchorPoint = scope:Computed(function(use): Vector2
						return if use(compact) then Vector2.new(1, 0.5) else Vector2.new(0.5, 1)
					end),
					Position = scope:Computed(function(use): UDim2
						return if use(compact) then UDim2.new(1, -56, 0.5, 0) else UDim2.new(0.5, 0, 1, -10)
					end),
					Size = scope:Computed(function(use): UDim2
						return if use(compact) then UDim2.fromOffset(150, 44) else UDim2.new(1, -24, 0, 44)
					end),
					OnClick = function()
						call("AnglerOrderHandIn", index, "fishorder.handedIn")
					end,
				}),
			},
		})
	end

	local plateLine = function(order: number, text: any, color: Color3?, size: number?): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = scope:Computed(function(use): UDim2
				return if use(compact) then UDim2.new(0, 190, 1, 0) else UDim2.new(1, 0, 0, size or 24)
			end),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = color or Theme.Iron.Text,
			TextWrapped = true,
		})
	end

	local plate = scope:New("Frame")({
		Size = scope:Computed(function(use): UDim2
			return if use(compact) then UDim2.new(1, 0, 0, 40) else UDim2.new(0, 190, 1, 0)
		end),
		BackgroundColor3 = SLATE,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Dark, Thickness = 2 }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 10),
				PaddingBottom = UDim.new(0, 10),
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(compact) then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
				end),
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 10),
			}),
			plateLine(1, Text.T(scope, "fishorder.quote"), Theme.Iron.TextMuted, 60),
			plateLine(
				2,
				scope:Computed(function(use): string
					local now = use(clock)
					local _, h, m = Time.split(Time.nextDayAt(now) - now)
					return Text.get(use, "fishorder.newIn", { h = h, m = m })
				end)
			),
			plateLine(
				3,
				scope:Computed(function(use): string
					local doneN = FishOrders.summary(use(state), have(use))
					return Text.get(use, "fishorder.today", { done = doneN, max = AtlasData.ORDERS })
				end)
			),
			plateLine(
				4,
				scope:Computed(function(use): string
					return Text.get(use, "fishorder.swaps", { n = FishOrders.swapsLeft(use(state)) })
				end),
				Theme.Iron.Success
			),
		},
	})

	local notes = {}
	for i = 1, AtlasData.ORDERS do
		table.insert(notes, note(i))
	end

	return scope:New("Frame")({
		Name = "AnglerOrders",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = CORK,
		Visible = props.Visible,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 12),
				PaddingBottom = UDim.new(0, 12),
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
			}),
			plate,
			scope:New("Frame")({
				Position = scope:Computed(function(use): UDim2
					return if use(compact) then UDim2.fromOffset(0, 48) else UDim2.fromOffset(204, 8)
				end),
				Size = scope:Computed(function(use): UDim2
					return if use(compact) then UDim2.new(1, 0, 1, -48) else UDim2.new(1, -204, 1, -8)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = scope:Computed(function(use): Enum.FillDirection
							return if use(compact) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
						end),
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 14),
					}),
					notes :: any,
				},
			}),
			-- nothing to order yet (no rod in the backpack)
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(204, 0),
				Size = UDim2.new(1, -204, 1, 0),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					local s = use(state)
					return s == nil or #s.list == 0
				end),
				Text = Text.T(scope, "fishorder.none"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = PAPER,
				TextWrapped = true,
			}),
		},
	})
end

return AnglerOrders
