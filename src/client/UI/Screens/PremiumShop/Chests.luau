--!strict
-- Dragon Shop, "Chests" tab (owner 2026-12-25; Data/Chests, Logic/Chests): four chests as cards (the chest in 3D, what
-- is in it in one line, "Contents & odds", the price) and, for the chosen one, everything the player can draw from it,
-- group by group, each thing with its chance; a cosmetic opens the wardrobe tried on. The list is the server's own
-- (Logic/Chests.outcomes over the same account), so owned things leave it at once and the odds follow.
-- Buying asks first, then UI/ChestReveal shows what came out.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Cards = require(script.Parent.Cards)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ChestFigure = require(script.Parent.Parent.Parent.Components.ChestFigure)
local ChestLogic = require(ReplicatedStorage.Shared.Logic.Chests)
local ChestOutcome = require(script.Parent.Parent.Parent.ChestOutcome)
local ChestReveal = require(script.Parent.Parent.Parent.ChestReveal)
local Chests = require(ReplicatedStorage.Shared.Data.Chests)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Device = require(script.Parent.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local PremiumConfirm = require(script.Parent.Parent.Parent.PremiumConfirm)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local ChestsTab = {}

-- the chest whose contents are open; kept while the window is closed (trying a thing on in the wardrobe)
local chosen = Fusion.scoped(Fusion):Value(nil :: string?)

local GAP = 8
local PAD = 8
local NOTE = 18
-- a chest's card is a row, so all four stand in the window at once
local CARD_HEIGHT = Theme.Size.MinTouch * 2 + 6 + PAD * 2
local CARD_FIGURE = 128
local CARD_BUTTONS = 172
local TILE = 60 -- height of one thing in the contents
local TILE_ICON = 44
local PCT = 84 -- the column of the chances

type Live = {
	context: Fusion.Computed<ChestLogic.Context>,
	account: Fusion.Computed<Premium.ShopAccount>,
	restricted: Fusion.Value<boolean>,
}

local function tableOr(value: any): any
	return if type(value) == "table" then value else {}
end

local function live(scope: Scope): Live
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local pets = State.Value({ "account", "pets", "owned" })
	local autoPotion = State.Value({ "account", "autoPotion" })
	local mounts = State.Value({ "character", "mounts", "owned" })
	local class = State.Value({ "character", "class" })
	local look = State.Value({ "character", "look" })
	local shards = State.Value({ "account", "dragonShards" })
	local limits = State.Value({ "account", "shopLimits" })
	-- nil while unknown = restricted, like the server (PlayerPolicyService)
	local restricted = scope:Value(true)
	local player = Players.LocalPlayer
	local function readPolicy()
		restricted:set(player:GetAttribute("PaidRandomRestricted") ~= false)
	end
	readPolicy()
	table.insert(scope, player:GetAttributeChangedSignal("PaidRandomRestricted"):Connect(readPolicy))
	return {
		context = scope:Computed(function(use): ChestLogic.Context
			return {
				classId = use(class),
				sex = CharacterLook.fitOf(use(look)),
				owned = tableOr(use(owned)),
				pets = tableOr(use(pets)),
				mounts = tableOr(use(mounts)),
				autoPotionForever = tableOr(use(autoPotion)).permanent == true,
				offered = CosmeticLook.offered,
			}
		end),
		account = scope:Computed(function(use): Premium.ShopAccount
			local saved = use(limits)
			return {
				dragonShards = use(shards) or 0,
				shopLimits = if type(saved) == "table" then saved else nil,
			}
		end),
		restricted = restricted,
	}
end

-- Asks, pays and shows what came out. The odds shown go along: the server refuses when they changed.
local function buy(chest: Chests.Chest, list: { ChestLogic.Outcome }, balance: number, ctx: Cards.Ctx)
	Net.Send("PremiumFunnel", "shop", "item")
	PremiumConfirm.modal({
		Title = Text.now("premium.confirm.title"),
		Message = PremiumConfirm.describe({
			name = Text.now(`premium.chest.{chest.key}`),
			price = chest.price,
			shards = balance,
			remote = "PremiumChest",
			arg = chest.key,
		}, "confirm"),
		Details = Text.now("premium.chest.rules"),
		ConfirmText = Text.now("premium.confirm.buy", { price = Format.number(chest.price) }),
		CancelText = Text.now("common.cancel"),
		Icon = "◆",
		OnConfirm = function(_text: string): (boolean, string?)
			local ok, err, id = Net.Invoke("PremiumChest", chest.key, ChestLogic.signature(list))
			if not ok then
				Sounds.play("error")
				local text = Text.now(err or "error.internal")
				if err == "premium.error.oddsChanged" then
					Toast.push(text, "error") -- the dialog closes: the new odds stand in the window behind it
					return true, nil
				end
				return false, text
			end
			Sounds.play("coin")
			for _, outcome in list do
				if outcome.id == id then
					ChestReveal.show(chest, outcome, ctx.OpenWardrobe)
					break
				end
			end
			return true, nil
		end,
	})
end

type Offer = {
	list: Fusion.Computed<{ ChestLogic.Outcome }>,
	signature: Fusion.Computed<number>, -- changes only when the list does (riding rewrites the mounts all the time)
	button: (scope: Scope, order: number, size: UDim2) -> Instance,
	note: Fusion.Computed<string>,
}

-- One chest's outcomes, its buy button and the line under it (today's limit, or why it cannot be bought).
local function offerOf(scope: Scope, chest: Chests.Chest, l: Live, ctx: Cards.Ctx): Offer
	local entry = ChestLogic.entryOf(chest)
	local list = scope:Computed(function(use): { ChestLogic.Outcome }
		return ChestLogic.outcomes(chest, use(l.context))
	end)
	local err = scope:Computed(function(use): string?
		local ok, e = ChestLogic.canBuy(chest, use(l.account), os.time(), use(l.restricted), use(list))
		return if ok then nil else e
	end)
	local function blocked(use: Fusion.Use): (string?, string?, { [string]: any })
		return Premium.blockedText(entry, use(err), use(l.account), os.time())
	end
	return {
		list = list,
		signature = scope:Computed(function(use): number
			return ChestLogic.signature(use(list))
		end),
		note = scope:Computed(function(use): string
			if use(err) == "premium.error.chestEmpty" then
				return Text.get(use, "premium.chest.empty")
			end
			local _, key, args = blocked(use)
			if key then
				return Text.get(use, key, args)
			end
			local today = Premium.usedOf(entry, use(l.account), os.time())
			return Text.get(use, "premium.service.limit", { used = today, max = chest.dailyLimit })
		end),
		button = function(s: Scope, order: number, size: UDim2): Instance
			return Cards.priceButton(s, {
				Name = "Buy",
				LayoutOrder = order,
				Size = size,
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = s:Computed(function(use): string
					local key, _, args = blocked(use)
					return if key then Text.get(use, key, args) else `◆ {Format.number(chest.price)}`
				end),
				Disabled = s:Computed(function(use): boolean
					return use(err) ~= nil
				end),
				OnClick = function()
					buy(chest, Fusion.peek(list), Fusion.peek(l.account).dragonShards, ctx)
				end,
			})
		end,
	}
end

-- "0,94118%" in Polish, "0.94118%" in English
local function percent(scope: Scope, chance: number): Fusion.UsedAs<string>
	return scope:Computed(function(use): string
		local mark = Text.get(use, "format.decimal")
		return `{(string.gsub(ChestLogic.percent(chance), "%.", mark))}%`
	end)
end

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

local function card(scope: Scope, chest: Chests.Chest, order: number, l: Live, ctx: Cards.Ctx, open: () -> ()): Instance
	local offer = offerOf(scope, chest, l, ctx)
	local wide = UDim2.new(1, 0, 0, Theme.Size.MinTouch)
	local left = PAD + CARD_FIGURE + GAP
	local function text(y: number, height: number, props: { [string]: any }): Instance
		props.Position = UDim2.fromOffset(left, y)
		props.Size = UDim2.new(1, -(left + CARD_BUTTONS + PAD + GAP), 0, height)
		props.TextXAlignment = Enum.TextXAlignment.Left
		return label(scope, props)
	end
	return scope:New("Frame")({
		Name = chest.key,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, CARD_HEIGHT),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Rarities.get(chest.tier).nightColor,
				Thickness = Theme.Stroke.Normal,
				Transparency = 0.35,
			}),
			ChestFigure(scope, {
				Chest = chest,
				Position = UDim2.fromOffset(PAD, 2),
				Size = UDim2.new(0, CARD_FIGURE, 1, -4),
			}),
			text(10, 26, {
				Text = Text.T(scope, `premium.chest.{chest.key}`),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
			}),
			text(38, 40, {
				Text = Text.T(scope, `premium.chest.{chest.key}.short`),
				TextWrapped = true,
				TextYAlignment = Enum.TextYAlignment.Top,
			}),
			text(CARD_HEIGHT - PAD - NOTE - 2, NOTE, { Text = offer.note, TextSize = Theme.TextSize.Caption }),
			scope:New("Frame")({
				Name = "Buttons",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -PAD, 0, PAD),
				Size = UDim2.new(0, CARD_BUTTONS, 1, -PAD * 2),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					Button(scope, {
						Name = "Contents",
						LayoutOrder = 1,
						Size = wide,
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "premium.chest.contents"),
						OnClick = open,
					}),
					offer.button(scope, 2, wide),
				},
			}),
		} :: any,
	})
end

-- One thing in the contents: picture, name, kind, chance.
local function tile(scope: Scope, outcome: ChestLogic.Outcome, order: number, ctx: Cards.Ctx): Instance
	local def = if outcome.kind == "cosmetic" then Cosmetics.get(outcome.id) else nil
	local left = TILE_ICON + 2 * GAP
	local look: { [any]: any } = {
		Name = outcome.id,
		LayoutOrder = order,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("Frame")({
				Name = "Icon",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, GAP, 0.5, 0),
				Size = UDim2.fromOffset(TILE_ICON, TILE_ICON),
				BackgroundTransparency = 1,
				[Children] = ChestOutcome.icon(scope, outcome, TILE_ICON),
			}),
			label(scope, {
				Name = "Name",
				Position = UDim2.fromOffset(left, if def then 8 else 4),
				-- goods have no second line (their group says what they are): a long name wraps there
				Size = if def then UDim2.new(1, -(left + 4), 0, 22) else UDim2.new(1, -(left + GAP + PCT), 1, -8),
				Text = ChestOutcome.name(scope, outcome),
				TextWrapped = def == nil,
				FontFace = Theme.Fonts.BodyMedium,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			(if def
				then label(scope, {
					Name = "Kind",
					Position = UDim2.fromOffset(left, 31),
					Size = UDim2.new(1, -(left + GAP + PCT), 0, 20),
					Text = ChestOutcome.kindText(scope, outcome),
					TextSize = Theme.TextSize.Caption,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
				else nil) :: any,
			label(scope, {
				Name = "Chance",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -GAP, 0, if def then 31 else 20),
				Size = UDim2.fromOffset(PCT, 20),
				Text = percent(scope, outcome.chance),
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
		},
	}
	if not def then
		return scope:New("Frame")(look :: any)
	end
	look.Text = ""
	look.AutoButtonColor = true
	look[OnEvent("Activated")] = function()
		Sounds.play("click")
		ctx.OpenWardrobe({ kind = def.kind :: string, try = def.id })
	end
	return scope:New("TextButton")(look :: any)
end

local function columns(scope: Scope): Instance
	return scope:New("UIGridLayout")({
		SortOrder = Enum.SortOrder.LayoutOrder,
		CellPadding = UDim2.fromOffset(GAP, GAP),
		CellSize = UDim2.new(0.5, -GAP / 2, 0, TILE),
	})
end

-- Everything in `chest`, by group, the best group first.
local function contents(scope: Scope, chest: Chests.Chest, l: Live, ctx: Cards.Ctx, back: () -> ()): { any }
	local offer = offerOf(scope, chest, l, ctx)
	local touch = Fusion.peek(Device.Touch)
	return {
		scope:New("Frame")({
			Name = "Head",
			LayoutOrder = 1,
			Size = UDim2.new(1, 0, 0, 112),
			BackgroundTransparency = 1,
			[Children] = {
				Button(scope, {
					Name = "Back",
					Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
					Variant = "secondary",
					Text = "◀",
					OnClick = back,
				}),
				ChestFigure(scope, {
					Chest = chest,
					Position = UDim2.fromOffset(Theme.Size.MinTouch, 0),
					Size = UDim2.fromOffset(if touch then 110 else 130, 112),
				}),
				label(scope, {
					Name = "Title",
					Position = UDim2.fromOffset(if touch then 158 else 180, 14),
					Size = UDim2.new(1, -(if touch then 158 else 180) - 172, 0, 28),
					Text = Text.T(scope, `premium.chest.{chest.key}`),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				label(scope, {
					Name = "Rule",
					Position = UDim2.fromOffset(if touch then 158 else 180, 44),
					Size = UDim2.new(1, -(if touch then 158 else 180) - 172, 0, 60),
					Text = Text.T(scope, "premium.chest.one"),
					TextWrapped = true,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Top,
				}),
				scope:New("Frame")({
					Name = "Buy",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, 0, 0, 20),
					Size = UDim2.fromOffset(160, 74),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
						offer.button(scope, 1, UDim2.new(1, 0, 0, 48)),
						label(scope, { LayoutOrder = 2, Size = UDim2.new(1, 0, 0, NOTE), Text = offer.note }),
					},
				}),
			},
		}),
		-- rebuilt only when something leaves or joins the list
		scope:Computed(function(use, s: Scope): { any }
			use(offer.signature)
			local list = Fusion.peek(offer.list)
			local out: { any } = {}
			for g, group in chest.groups do
				local tiles: { any } = { columns(s) }
				local sum = 0
				for i, outcome in list do
					if outcome.group == group.id then
						sum += outcome.chance
						table.insert(tiles, tile(s, outcome, i, ctx))
					end
				end
				if sum > 0 then
					local order = 10 + (#chest.groups - g) * 2 -- the last group is the best one
					local color = Rarities.get(group.tier).nightColor
					table.insert(
						out,
						s:New("Frame")({
							Name = `Head_{group.id}`,
							LayoutOrder = order,
							Size = UDim2.new(1, 0, 0, 30),
							BackgroundTransparency = 1,
							[Children] = {
								label(s, {
									Size = UDim2.new(1, -PCT - GAP, 1, 0),
									Text = Text.T(s, `premium.chest.group.{group.id}`),
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Body,
									TextColor3 = color,
									TextXAlignment = Enum.TextXAlignment.Left,
									TextYAlignment = Enum.TextYAlignment.Bottom,
								}),
								label(s, {
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.new(1, -GAP, 0, 0),
									Size = UDim2.new(0, PCT, 1, 0),
									Text = percent(s, sum),
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Body,
									TextColor3 = color,
									TextXAlignment = Enum.TextXAlignment.Right,
									TextYAlignment = Enum.TextYAlignment.Bottom,
								}),
							},
						})
					)
					table.insert(
						out,
						s:New("Frame")({
							Name = group.id,
							LayoutOrder = order + 1,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = tiles,
						})
					)
				end
			end
			return out
		end),
		Cards.note(scope, 100, "premium.chest.rounded", "premium.chest.rules"),
	}
end

function ChestsTab.build(scope: Scope, ctx: Cards.Ctx): { any }
	local l = live(scope)
	return {
		scope:Computed(function(use, s: Scope): { any }
			local key = use(chosen)
			local chest = if key then Chests.get(key) else nil
			if chest then
				return contents(s, chest, l, ctx, function()
					chosen:set(nil)
					ctx.ScrollTop()
				end)
			end
			local cards: { any } = {}
			for i, each in Chests.list do
				table.insert(
					cards,
					card(s, each, i, l, ctx, function()
						chosen:set(each.key)
						ctx.ScrollTop()
					end)
				)
			end
			return cards
		end),
	}
end

return ChestsTab
