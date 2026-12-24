--!strict
-- The catch card (owner 2026-12-16, round lowienie-R02 card lowienie.karta_polowu v2, art/zespol/lowienie/karta/):
-- after a caught fish, for SHOW seconds (LEGEND_SHOW for a legendary fish) an iron card stands where the minigame's
-- panel was (Logic/WorldLayout.fishing): the item in a medallion ringed in its rarity colour, the name in that colour
-- (x n), then one line: a fish's kilograms, size stars and value; a find's use ("Do czego"); a chest's loot as a row of
-- icons with counts. A badge on the top edge says NOWY GATUNEK! / REKORD! / LEGENDA!, a tag "Ławica x2" during a shoal,
-- a thin bar runs out with the time and the recast hint sits under the card. A click closes it. Gold instead of red
-- for the legendary fish (the game's rarity 5 colour is red).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- What the server's FishingResult returns (Services/FishingService.catch).
export type Catch = {
	fish: string?,
	find: boolean?,
	n: number?,
	rarity: number?,
	chest: boolean?,
	gold: number?,
	legendary: boolean?,
	kg: number?,
	stars: number?,
	new: boolean?,
	record: boolean?,
	previous: number?,
	drops: { { id: string, n: number } }?,
	shoal: boolean?,
}

export type Props = {
	Card: Fusion.Value<Catch?>,
	Shown: Fusion.Value<number>, -- bumped for every card (the timer restarts)
}

local CatchCard = {}
CatchCard.SHOW = 3
CatchCard.LEGEND_SHOW = 5
local MAX_DROPS = 4

local LEGEND = Theme.FishBoard.Legend

local function colorOf(card: Catch?): Color3
	if not card then
		return Theme.Iron.Text
	end
	if card.legendary or (card.rarity or 1) >= 5 then
		return LEGEND
	end
	if card.chest and not card.fish then
		return Theme.Brass.Bright
	end
	return ItemText.rarityColor(card.rarity)
end

function CatchCard.kgText(use: Fusion.Use, kg: number): string
	local text = string.format("%.1f", kg)
	return (string.gsub(text, "%.", Text.get(use, "format.decimal")))
end

function CatchCard.stars(n: number): string
	return string.rep("★", n) .. string.rep("☆", 3 - n)
end

-- The one line under the name.
local function lineOf(use: Fusion.Use, card: Catch): string
	if card.fish and not card.find then
		local parts = {}
		if card.kg then
			table.insert(parts, `{CatchCard.kgText(use, card.kg)} kg  {CatchCard.stars(card.stars or 0)}`)
		end
		local def = Items.get(card.fish)
		local price = if def then ((def :: any).price or 0) * (card.n or 1) else 0
		if price > 0 then
			table.insert(parts, Text.get(use, "fish.card.value", { gold = price }))
		end
		if card.record and card.previous then
			table.insert(parts, Text.get(use, "fish.card.was", { kg = CatchCard.kgText(use, card.previous) }))
		end
		return table.concat(parts, "   ")
	end
	if card.fish and card.find then
		local key = `fish.use.{card.fish}`
		if Locale.has(key) then
			return Text.get(use, "fish.card.use", { use = Text.get(use, key) })
		end
		return ""
	end
	return ""
end

local function badgeOf(use: Fusion.Use, card: Catch?): string?
	if not card then
		return nil
	end
	if card.legendary then
		return Text.get(use, "fish.card.legend")
	elseif card.new then
		return Text.get(use, "fish.card.new")
	elseif card.record then
		return Text.get(use, "fish.card.record")
	end
	return nil
end

function CatchCard.new(scope: Scope, props: Props): Instance
	local layout = scope:Computed(function(use): WorldLayout.Fishing
		local hud: Vector2 = use(Scale.HudSize)
		local bar = use(Scale.TopBar) / use(Scale.Value)
		return WorldLayout.fishing({ w = hud.X, h = hud.Y + bar }, bar, use(PhoneLayout.Compact))
	end)
	local compact = scope:Computed(function(use): boolean
		return use(layout).compact
	end)
	local timeLeft = scope:Value(0)
	local visible = scope:Value(false)

	-- a fresh card: show it and run the timer bar down
	scope:Observer(props.Shown):onChange(function()
		local card = Fusion.peek(props.Card)
		if not card then
			visible:set(false)
			return
		end
		local token = Fusion.peek(props.Shown)
		local total = if card.legendary then CatchCard.LEGEND_SHOW else CatchCard.SHOW
		visible:set(true)
		task.spawn(function()
			local started = os.clock()
			while Fusion.peek(props.Shown) == token do
				local left = total - (os.clock() - started)
				if left <= 0 then
					visible:set(false)
					return
				end
				timeLeft:set(left / total)
				task.wait(0.05)
			end
		end)
	end)

	local color = scope:Computed(function(use): Color3
		return colorOf(use(props.Card))
	end)
	local size = scope:Computed(function(use): Vector2
		return if use(compact) then Vector2.new(300, 74) else Vector2.new(420, 104)
	end)
	local icon = scope:Computed(function(use): number
		return if use(compact) then 50 else 70
	end)
	local isChest = scope:Computed(function(use): boolean
		local card = use(props.Card)
		return card ~= nil and card.chest == true and card.fish == nil
	end)

	local dropSlots = {}
	for i = 1, MAX_DROPS do
		local drop = scope:Computed(function(use): { id: string, n: number }?
			local card = use(props.Card)
			return card and card.drops and card.drops[i]
		end)
		table.insert(
			dropSlots,
			scope:New("Frame")({
				LayoutOrder = i,
				Size = UDim2.fromOffset(62, 30),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(drop) ~= nil
				end),
				[Children] = {
					ItemIcon(scope, {
						Def = scope:Computed(function(use): Items.ItemDef?
							local d = use(drop)
							return if d then Items.get(d.id) else nil
						end),
						Size = UDim2.fromOffset(28, 28),
						Position = UDim2.fromOffset(0, 1),
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(31, 0),
						Size = UDim2.new(1, -31, 1, 0),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local d = use(drop)
							return if d then `×{d.n}` else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				},
			})
		)
	end

	local card = scope:New("TextButton")({
		Name = "CatchCard",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = scope:Computed(function(use): UDim2
			local panel = use(layout).panel
			return UDim2.fromOffset((panel.left + panel.right) / 2, panel.bottom - (if use(compact) then 30 else 40))
		end),
		Size = scope:Computed(function(use): UDim2
			local s = use(size)
			return UDim2.fromOffset(s.X, s.Y)
		end),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.06,
		Visible = visible,
		[OnEvent("Activated")] = function()
			visible:set(false)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				Color = color,
				Thickness = scope:Computed(function(use): number
					local c = use(props.Card)
					return if c and c.legendary then 3 else 2
				end),
			}),
			-- the medallion
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 12, 0.5, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(icon), use(icon))
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({ Color = color, Thickness = 3 }),
					ItemIcon(scope, {
						Def = scope:Computed(function(use): Items.ItemDef?
							local c = use(props.Card)
							return if c and c.fish then Items.get(c.fish) else nil
						end),
						Fallback = "▣",
						Visible = scope:Computed(function(use): boolean
							return not use(isChest)
						end),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.66, 0.66),
					}),
					-- a chest from the water
					ArtIcon(scope, {
						Name = "Chest",
						Key = UiArt.hudIcon("login"),
						Glyph = "▣",
						GlyphColor = Theme.Brass.Bright,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.7, 0.7),
						Visible = isChest,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
					}),
				},
			}),
			-- the name (x n)
			scope:New("TextLabel")({
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(icon) + 24, if use(compact) then 8 else 16)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(icon) + 34), 0, if use(compact) then 26 else 34)
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local c = use(props.Card)
					if not c then
						return ""
					end
					if not c.fish then
						return Text.get(use, "fish.card.chest")
					end
					local name = ItemText.get(use, c.fish)
					return if (c.n or 1) > 1 then `{name} ×{c.n}` else name
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.Display,
				TextSize = scope:Computed(function(use): number
					return if use(compact) then Theme.TextSize.Body else Theme.TextSize.Large
				end),
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- the line: kilograms, stars, value / the use / (chest) the loot row
			scope:New("TextLabel")({
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(icon) + 24, if use(compact) then 36 else 52)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(icon) + 34), 0, 26)
				end),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(isChest)
				end),
				Text = scope:Computed(function(use): string
					local c = use(props.Card)
					return if c then lineOf(use, c) else ""
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = scope:Computed(function(use): number
					return if use(compact) then Theme.TextSize.Caption else Theme.TextSize.Small
				end),
				TextColor3 = Theme.Iron.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("Frame")({
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(icon) + 24, if use(compact) then 36 else 50)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(icon) + 34), 0, 30)
				end),
				BackgroundTransparency = 1,
				Visible = isChest,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					CurrencyIcon(scope, {
						Currency = "gold",
						LayoutOrder = -1,
						Size = UDim2.fromOffset(22, 30),
						Surface = "iron",
						Visible = scope:Computed(function(use): boolean
							local c = use(props.Card)
							return c ~= nil and (c.gold or 0) > 0
						end),
					}),
					scope:New("TextLabel")({
						LayoutOrder = 0,
						Size = UDim2.fromOffset(46, 30),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local c = use(props.Card)
							return if c and (c.gold or 0) > 0 then tostring(c.gold) else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Brass.Bright,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					dropSlots :: any,
				},
			}),
			-- the badge on the top edge
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0),
				Size = UDim2.fromOffset(170, 24),
				BackgroundColor3 = color,
				Visible = scope:Computed(function(use): boolean
					return badgeOf(use, use(props.Card)) ~= nil
				end),
				Text = scope:Computed(function(use): string
					return badgeOf(use, use(props.Card)) or ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Sunken,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			-- the shoal tag (top right, on the edge)
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -10, 0, 0),
				Size = UDim2.fromOffset(96, 22),
				BackgroundColor3 = Theme.Iron.Sunken,
				Visible = scope:Computed(function(use): boolean
					local c = use(props.Card)
					return c ~= nil and c.shoal == true
				end),
				Text = Text.T(scope, "fish.card.shoal"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Link,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Iron.Link, Thickness = 1 }),
				},
			}),
			-- the time bar
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 10, 1, -6),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(use(timeLeft), -20, 0, 4)
				end),
				BackgroundColor3 = color,
				BackgroundTransparency = 0.25,
				BorderSizePixel = 0,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
			}),
			-- the recast hint under the card
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 1, 6),
				Size = UDim2.fromOffset(260, 26),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = 0.15,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(compact) then "fish.recastTouch" else "fish.recast")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Text,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
		},
	})
	return card
end

return CatchCard
