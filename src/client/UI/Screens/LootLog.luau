--!strict
-- Loot log window (S20, DESIGN §5.9): the last 50 items from character.lootLog, opened from the backpack.
-- S136: moved out of LootComfortController so the window checklist (Data/UiWindows) sees the file; on parchment,
-- one ListRow per entry (item name in its rarity colour, time and source as the second line).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's rows: an entry is
-- ListRow's Tall row (Theme.Size.RowHeightTall, 64; it was 56), the height made for a second line.
-- Audit przedmioty-lup 2026-12-15 (P8): the item's icon in a frame of its rarity, "Lv 23" instead of "(23)", "teraz"
-- under a minute, and on top one line of what this session brought (UI/LootSession: gold, materials, equipment from
-- Unique). No filter: 50 rows read fine (GUST "Funkcje").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EmptyState = require(script.Parent.Parent.Components.EmptyState)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ListRow = require(script.Parent.Parent.Components.ListRow)
local LootSession = require(script.Parent.Parent.LootSession)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local ICON = 40

local function timeAgo(use: Fusion.Use, at: number): string
	local seconds = math.max(0, os.time() - at)
	if seconds < 60 then
		return Text.get(use, "lootlog.now")
	elseif seconds < 3600 then
		return `{math.floor(seconds / 60)} min`
	elseif seconds < 86400 then
		return `{math.floor(seconds / 3600)} h`
	end
	return `{math.floor(seconds / 86400)} d`
end

-- "Ta sesja · złoto 3 420 · materiały 41 · Unikaty 2" (nothing before the first gold or item).
local function sessionLine(use: Fusion.Use): string?
	local parts: { string } = {}
	local gold = use(LootSession.Gold)
	if gold > 0 then
		table.insert(parts, Text.get(use, "lootlog.gold", { n = Format.number(gold) }))
	end
	local materials = use(LootSession.Materials)
	if materials > 0 then
		table.insert(parts, Text.get(use, "lootlog.mats", { n = materials }))
	end
	local equipment = use(LootSession.Equipment)
	for rarity = Rarities.MAX, Rarities.UNIQUE, -1 do
		local n = equipment[rarity]
		if n and n > 0 then
			local name = Text.get(use, Rarities.get(rarity).shortKey)
			table.insert(parts, Text.get(use, "lootlog.count", { name = name, n = n }))
		end
	end
	if #parts == 0 then
		return nil
	end
	return `{Text.get(use, "lootlog.session")} · {table.concat(parts, " · ")}`
end

local function LootLog(scope: Scope): Fusion.Child
	local log = State.Value({ "character", "lootLog" })
	local empty = EmptyState(scope, {
		Key = UiArt.hudIcon("inventory"),
		Text = Text.T(scope, "lootlog.empty"),
		Hint = Text.T(scope, "lootlog.empty.hint"),
		Visible = scope:Computed(function(use): boolean
			local list = use(log)
			return type(list) ~= "table" or #list == 0
		end),
	})
	local rowsList = scope:New("ScrollingFrame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:Computed(function(use, s: Scope): { Instance }
				local list = use(log)
				local rows = {}
				local session = sessionLine(use)
				if session then
					table.insert(
						rows,
						s:New("TextLabel")({
							Name = "Session",
							LayoutOrder = 0,
							Size = UDim2.new(1, 0, 0, Theme.Size.RowHeight),
							BackgroundTransparency = 1,
							Text = session,
							TextTruncate = Enum.TextTruncate.AtEnd,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Heading,
							TextXAlignment = Enum.TextXAlignment.Left,
							[Children] = {
								s:New("UIPadding")({ PaddingLeft = UDim.new(0, Theme.Padding.Medium) }),
							},
						})
					)
				end
				if type(list) ~= "table" or #list == 0 then
					return rows
				end
				for i, entry in list do
					local monster = entry.src and Monsters.get(entry.src)
					local map = entry.map and Maps.get(entry.map)
					local source = if monster then Text.get(use, monster.nameKeys.normal) else ""
					if map then
						source = if source ~= ""
							then `{source}, {Text.get(use, map.nameKey)}`
							else Text.get(use, map.nameKey)
					end
					local name = ItemText.marked(ItemText.get(use, entry.id, nil, entry.el), entry.rarity)
					local colour = Theme.hex(ItemText.rarityName(entry.rarity or 1, "paper"))
					table.insert(
						rows,
						ListRow(s, {
							LayoutOrder = i,
							Index = i,
							Tall = true,
							RichText = true,
							Inset = ICON + Theme.Padding.Medium,
							Text = `<font color="{colour}">{name}</font>  {Text.get(use, "lootlog.level", {
								n = entry.ilvl or 1,
							})}`,
							Sub = Text.get(use, "lootlog.sub", { time = timeAgo(use, entry.at or 0), source = source }),
							[Children] = {
								s:New("Frame")({
									Name = "Icon",
									AnchorPoint = Vector2.new(0, 0.5),
									Position = UDim2.new(0, Theme.Padding.Small, 0.5, 0),
									Size = UDim2.fromOffset(ICON, ICON),
									BackgroundColor3 = Theme.Paper.Sunken,
									[Children] = {
										s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
										s:New("UIStroke")({
											ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
											Thickness = Theme.Stroke.Normal,
											Color = ItemText.rarityFrame(entry.rarity or 1, "paper"),
										}),
										ItemIcon(s, {
											Def = Items.get(entry.id),
											Element = entry.el,
											AnchorPoint = Vector2.new(0.5, 0.5),
											Position = UDim2.fromScale(0.5, 0.5),
											Size = UDim2.fromOffset(ICON - 6, ICON - 6),
										}),
									},
								}),
							},
						})
					)
				end
				return rows
			end) :: any,
		},
	})
	return { empty, rowsList }
end

return LootLog
