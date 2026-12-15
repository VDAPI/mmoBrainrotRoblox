--!strict
-- Audit przedmioty-lup 2026-12-15 (P2): one line for one pickup, instead of a toast per item: the item's icon and its
-- name in its rarity colour (UI/ItemText on iron), "×N" for a stack, at most 3 entries (best first, Logic/LootBags.line)
-- and "and N more". It goes through UI/Notify as a toast that never waits in combat (the loot is picked up between
-- blows) and stays 3.5 s; the same line again within 10 s is one entry with "×N".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.ItemIcon)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LootBags = require(ReplicatedStorage.Shared.Logic.LootBags)
local Notify = require(script.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Types = require(ReplicatedStorage.Shared.Types)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local LootLine = {}

local MAX = 3
local SECONDS = 3.5
local ICON = 22

local function entryName(entry: LootBags.LineItem): string
	-- the rarity's diamonds before the name (ItemText.marked, audyt-plecak2 P1)
	local name = ItemText.marked(ItemText.name(entry.id, entry.up, entry.el), entry.rarity)
	return if entry.n > 1 then `{name} ×{entry.n}` else name
end

local function label(s: Scope, order: number, text: string, color: Color3, phone: boolean): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(0, 1),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Text = text,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = if phone then Theme.TextSize.Small else Theme.TextSize.Body,
		TextColor3 = color,
	})
end

-- Shows the line for `items` (nothing for an empty pickup).
function LootLine.push(items: { Types.ItemInstance })
	local list: { LootBags.LineItem } = {}
	for _, item in items do
		table.insert(list, { id = item.id, up = item.up, el = item.el, rarity = item.rarity, n = item.n })
	end
	local shown, rest = LootBags.line(list, MAX)
	if #shown == 0 then
		return
	end
	local plain: { string } = {}
	for _, entry in shown do
		table.insert(plain, entryName(entry))
	end
	local more = if rest > 0 then Text.now("loot.more", { n = rest }) else nil
	if more then
		table.insert(plain, more)
	end
	Notify.push({
		class = "toast",
		text = table.concat(plain, " · "),
		tone = "info",
		seconds = SECONDS,
		hold = false,
		build = function(s: Scope, live: Notify.Live): Instance
			local order = 0
			local children: { Instance } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 5),
				}),
			}
			for i, entry in shown do
				if i > 1 then
					order += 1
					table.insert(children, label(s, order, "·", Theme.Iron.TextMuted, live.phone))
				end
				order += 1
				table.insert(
					children,
					ItemIcon(s, {
						Def = Items.get(entry.id),
						Element = entry.el,
						Size = UDim2.fromOffset(ICON, ICON),
						LayoutOrder = order,
					})
				)
				order += 1
				table.insert(
					children,
					label(s, order, entryName(entry), ItemText.rarityName(entry.rarity, "iron"), live.phone)
				)
			end
			if more then
				order += 1
				table.insert(children, label(s, order, more, Theme.Iron.TextMuted, live.phone))
			end
			order += 1
			table.insert(
				children,
				s:New("TextLabel")({
					LayoutOrder = order,
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = s:Computed(function(use): string
						local n = use(live.count)
						return if n > 1 then `×{n}` else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = if live.phone then Theme.TextSize.Small else Theme.TextSize.Body,
					TextColor3 = Theme.Brass.Bright,
				})
			)
			return s:New("Frame")({
				Name = "LootLine",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = 0.08,
				ClipsDescendants = true,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Normal,
						Color = Theme.Brass.Line,
					}),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Small),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					s:New("Frame")({
						Name = "Row",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						[Children] = children,
					}),
				},
			})
		end,
	})
end

return LootLine
