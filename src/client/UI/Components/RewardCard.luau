--!strict
-- Owner 2026-12-29 (entry 109: handing a quest in felt like nothing): one look of a hand-in's reward wherever it is
-- shown, the conversation window (Screens/NpcDialog, until "Next") and the banner away from it (UI/QuestRewardBanner):
-- "Quest ukończony", the quest's name, the EXP with a bar that fills to its share of a level, the new level, then every
-- reward as a tile: the picture in its rarity frame with the name under it. `tiles` also draws the reward of the hand-in
-- page and the items to pick from (Screens/QuestDialog). Numbers from Logic/StoryRewards.Summary.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconLabel = require(script.Parent.IconLabel)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Mounts = require(ReplicatedStorage.Shared.Data.Mounts)
local SelectableSlot = require(script.Parent.SelectableSlot)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Tiles = {
	Key: string, -- keeps the slot ids apart
	Summary: StoryRewards.Summary,
	Slot: number, -- the picture's side
	LayoutOrder: number?,
	Center: boolean?,
	Exp: boolean?, -- the EXP as a tile too (the hand-in page; the card has its own line)
	Choice: { any }?, -- the items to pick one from, instead of the fixed rewards
	Picked: Fusion.Value<number?>?,
}

local RewardCard = {}

local GAP = 8
local BESIDE = 60 -- a tile is this much wider than its picture (the name's room)

-- The width of a tile and its height (the picture, two lines of the name).
function RewardCard.tileSize(slot: number): (number, number)
	return slot + BESIDE, slot + Theme.Stroke.Room + 2 * (Theme.TextSize.Caption + 3) + 4
end

local function tile(s: Scope, order: number, slot: number, picture: Instance, name: string, color: Color3): Instance
	local w, h = RewardCard.tileSize(slot)
	local holder = s:New("Frame")({
		Name = "Picture",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, Theme.Stroke.Room),
		Size = UDim2.fromOffset(slot, slot),
		BackgroundTransparency = 1,
	})
	picture.Parent = holder
	return s:New("Frame")({
		Name = "Tile",
		LayoutOrder = order,
		Size = UDim2.fromOffset(w, h),
		BackgroundTransparency = 1,
		[Children] = {
			holder,
			s:New("TextLabel")({
				Name = "TileName",
				Position = UDim2.fromOffset(0, slot + Theme.Stroke.Room + 4),
				Size = UDim2.new(1, 0, 1, -(slot + Theme.Stroke.Room + 4)),
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = name,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = color,
				TextYAlignment = Enum.TextYAlignment.Top,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- A picture that is no item (a currency, a mount, a look): the same square as a slot.
local function plate(s: Scope, slot: number, inside: Instance): Instance
	return s:New("Frame")({
		Name = "Plate",
		Size = UDim2.fromOffset(slot, slot),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Normal }),
			inside,
		},
	})
end

local function currency(s: Scope, slot: number, id: CurrencyIcon.Currency): Instance
	local side = math.floor(slot * 0.62)
	return plate(
		s,
		slot,
		CurrencyIcon(s, {
			Currency = id,
			Size = UDim2.fromOffset(side, side),
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
		})
	)
end

local function glyph(s: Scope, slot: number, text: string): Instance
	return plate(
		s,
		slot,
		s:New("TextLabel")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Paper.Heading,
		})
	)
end

local function nameOf(id: CurrencyIcon.Currency, n: number): string
	if id == "gold" then
		return Text.now("quest.reward.gold", { gold = Format.number(n) })
	elseif id == "exp" then
		return Text.now("quest.reward.exp", { exp = Format.number(n) })
	end
	local key = `currency.{id}.name`
	return if Locale.has(key, "pl") then `{Format.number(n)} {Text.now(key)}` else Format.number(n)
end

-- The reward tiles in a wrapping row; nil when there is nothing to show.
function RewardCard.tiles(s: Scope, props: Tiles): Instance?
	local summary = props.Summary
	local slot = props.Slot
	local list: { Instance } = {}
	local function add(picture: Instance, name: string, color: Color3?)
		table.insert(list, tile(s, #list + 1, slot, picture, name, color or Theme.Paper.Text))
	end
	local function addItem(item: any, picture: Instance)
		add(picture, ItemText.name(item.id, item.up, item.element), ItemText.rarityName(item.rarity))
	end
	local ctx = { hints = false, merchantOpen = false }
	local choice, picked = props.Choice, props.Picked
	if choice and picked then
		for i, item in choice do
			addItem(
				item,
				SelectableSlot(s, {
					Id = `rewardpick:{props.Key}:{i}`,
					Item = item,
					Size = slot,
					Selected = s:Computed(function(use): boolean
						return use(picked) == i
					end),
					OnToggle = function()
						picked:set(if Fusion.peek(picked) == i then nil else i)
					end,
				})
			)
		end
	else
		if props.Exp and summary.exp > 0 then
			add(currency(s, slot, "exp"), nameOf("exp", summary.exp))
		end
		if summary.item then
			addItem(
				summary.item,
				ItemSlot(s, {
					SlotId = `view:reward:{props.Key}:pick`,
					Item = summary.item,
					Size = slot,
					TooltipCtx = ctx,
				})
			)
		end
		if summary.gold > 0 then
			add(currency(s, slot, "gold"), nameOf("gold", summary.gold))
		end
		if (summary.marks or 0) > 0 then
			add(currency(s, slot, "huntmarks"), nameOf("huntmarks", summary.marks or 0))
		end
		if (summary.shards or 0) > 0 then
			add(currency(s, slot, "dragon"), nameOf("dragon", summary.shards or 0))
		end
		for i, entry in summary.items do
			if Items.get(entry.id) then
				local item = ItemRoll.makeStack(entry.id, entry.n, `reward:{props.Key}:{i}`)
				addItem(
					item,
					ItemSlot(s, {
						SlotId = `view:reward:{props.Key}:{i}`,
						Item = item,
						Size = slot,
						TooltipCtx = ctx,
					})
				)
			end
		end
		local mount = if summary.mount then Mounts.get(summary.mount) else nil
		if mount then
			add(glyph(s, slot, "»"), Text.now("quest.reward.mount", { name = Text.now(mount.nameKey) }))
		end
		local cosmetic = if summary.cosmetic then Cosmetics.get(summary.cosmetic) else nil
		if cosmetic then
			add(glyph(s, slot, cosmetic.icon), Text.now("quest.reward.cosmetic", { name = Text.now(cosmetic.nameKey) }))
		end
	end
	if #list == 0 then
		return nil
	end
	return s:New("Frame")({
		Name = "Tiles",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = if props.Center
					then Enum.HorizontalAlignment.Center
					else Enum.HorizontalAlignment.Left,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Wraps = true,
				Padding = UDim.new(0, GAP),
			}),
			list :: any,
		},
	})
end

-- "+245 EXP", the bar that fills to its share of a level and the share; nil without EXP.
local function expLine(s: Scope, order: number, summary: StoryRewards.Summary, big: boolean): Instance?
	if summary.exp <= 0 then
		return nil
	end
	local size = if big then Theme.TextSize.Title else Theme.TextSize.Large
	local pct = summary.pct
	local fill = s:New("Frame")({
		Name = "Fill",
		Size = UDim2.fromScale(0, 1),
		BackgroundColor3 = Theme.Resource.Exp,
		BorderSizePixel = 0,
		[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
	})
	task.delay(0.25, function()
		if fill.Parent then
			TweenService:Create(
				fill,
				TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ Size = UDim2.fromScale(math.clamp((pct or 0) / 100, 0.04, 1), 1) }
			):Play()
		end
	end)
	local function text(at: number, value: string, font: Font, px: number, color: Color3): Instance
		return s:New("TextLabel")({
			LayoutOrder = at,
			Size = UDim2.fromOffset(0, size + 6),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = value,
			FontFace = font,
			TextSize = px,
			TextColor3 = color,
		})
	end
	return s:New("Frame")({
		Name = "Exp",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, size + 6),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 12),
			}),
			text(1, `+{nameOf("exp", summary.exp)}`, Theme.Fonts.Display, size, Theme.Brass.Bright),
			if pct
				then s:New("Frame")({
					Name = "Bar",
					LayoutOrder = 2,
					Size = UDim2.fromOffset(if big then 150 else 120, 12),
					BackgroundColor3 = Theme.Resource.Track,
					BorderSizePixel = 0,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Thin }),
						fill,
					},
				}) :: any
				else nil,
			if pct
				then text(
					3,
					if pct < 1 then Text.now("story.card.shareLow") else Text.now("story.card.share", { pct = pct }),
					Theme.Fonts.BodyMedium,
					Theme.TextSize.Small,
					Theme.Paper.TextMuted
				) :: any
				else nil,
		},
	})
end

-- The rows of the card, centred, LayoutOrder 1 on. `Title` nil: the window's head names the quest already (a phone).
function RewardCard.rows(
	s: Scope,
	props: {
		Key: string,
		Title: string?,
		Summary: StoryRewards.Summary,
		Slot: number,
		Big: boolean,
		Level: number?, -- the level the hand-in brought
	}
): { Instance }
	local rows: { any } = {
		IconLabel(s, {
			LayoutOrder = 1,
			Key = UiArt.hudIcon("quests"),
			Glyph = "✓",
			Icon = 22,
			Text = Text.now("quest.banner.head"),
			Font = Theme.Fonts.BodyBold,
			Color = Theme.Mark.Ready,
		}),
	}
	local function line(order: number, text: string, size: number, color: Color3)
		table.insert(
			rows,
			s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, size + 6),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.Display,
				TextSize = size,
				TextColor3 = color,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		)
	end
	if props.Title then
		line(2, props.Title, if props.Big then Theme.TextSize.Title else Theme.TextSize.Large, Theme.Paper.Heading)
	end
	local exp = expLine(s, 3, props.Summary, props.Big)
	if exp then
		table.insert(rows, exp)
	end
	if props.Level then
		line(4, `▲ {Text.now("levelup.title", { level = props.Level })}`, Theme.TextSize.Large, Theme.Mark.Ready)
	end
	local tiles = RewardCard.tiles(s, {
		Key = props.Key,
		Summary = props.Summary,
		Slot = props.Slot,
		LayoutOrder = 5,
		Center = true,
	})
	if tiles then
		table.insert(rows, tiles)
	end
	return rows
end

return RewardCard
