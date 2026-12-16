--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md proposals 5 and 7): a hand-in's reward as it is shown after
-- the hand-in (Logic/StoryRewards.Summary): the share of a level in large type ("+45% poziomu") over a short EXP bar
-- that fills, the exact EXP under (i), and one row of chips (gold, Hunter's Marks, Dragon Shards, every item as a small
-- slot with its tooltip). Used by the reward banner (UI/QuestRewardBanner) and the chapter card (Screens/ChapterCard).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.ItemSlot)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local RewardSummary = {}

-- "+45% poziomu" ("<1% poziomu" under one percent), nil without a share.
function RewardSummary.shareText(pct: number?): string?
	if pct == nil then
		return nil
	end
	if pct < 1 then
		return Text.now("story.card.shareLow")
	end
	return Text.now("story.card.share", { pct = pct })
end

-- The share line: the big "+N% poziomu", a bar that fills to the share (a full bar past one level) and (i) with the
-- exact EXP. Nil without EXP.
function RewardSummary.share(
	s: Scope,
	summary: StoryRewards.Summary,
	order: number,
	textSize: number,
	barWidth: number,
	surface: Theme.SurfaceName?
): Instance?
	if summary.exp <= 0 then
		return nil
	end
	local share = RewardSummary.shareText(summary.pct)
	local expText = Text.now("quest.reward.exp", { exp = Format.number(summary.exp) })
	local fill = s:New("Frame")({
		Name = "Fill",
		Size = UDim2.fromScale(0, 1),
		BackgroundColor3 = Theme.Resource.Exp,
		BorderSizePixel = 0,
		[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
	})
	local target = math.clamp((summary.pct or 100) / 100, 0.04, 1)
	task.delay(0.25, function()
		if fill.Parent then
			TweenService:Create(
				fill,
				TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ Size = UDim2.fromScale(target, 1) }
			):Play()
		end
	end)
	return s:New("Frame")({
		Name = "Share",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, textSize + 8),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			s:New("TextLabel")({
				Name = "Pct",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(0, textSize + 8),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = share or expText,
				FontFace = Theme.Fonts.Display,
				TextSize = textSize,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.5,
			}),
			s:New("Frame")({
				Name = "Bar",
				LayoutOrder = 2,
				Size = UDim2.fromOffset(barWidth, 10),
				BackgroundColor3 = Theme.Resource.Track,
				BorderSizePixel = 0,
				Visible = share ~= nil and barWidth > 0,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Thin }),
					fill,
				},
			}),
			(if share
				then InfoTip.new(s, {
					Surface = surface or "iron",
					LayoutOrder = 3,
					Text = expText,
				})
				else nil) :: any,
		} :: any,
	})
end

local function chip(
	s: Scope,
	order: number,
	currency: CurrencyIcon.Currency,
	value: number,
	surface: Theme.SurfaceName
): Instance
	return s:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, 32),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 4),
			}),
			CurrencyIcon(
				s,
				{ Currency = currency, Size = UDim2.fromOffset(22, 22), LayoutOrder = 1, Surface = surface }
			),
			s:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, 32),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = Format.number(value),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.surface(surface).Text,
			}),
		},
	})
end

-- The chips: gold, marks, shards, then the reward items (`key` keeps the slot ids apart). `skipItem` leaves out the
-- chosen item (the chapter card shows it on its own). Nil when there is nothing to show.
function RewardSummary.chips(
	s: Scope,
	summary: StoryRewards.Summary,
	key: string,
	order: number,
	slotSize: number,
	skipItem: boolean?,
	surface: Theme.SurfaceName?
): Instance?
	local where: Theme.SurfaceName = surface or "iron"
	local list: { Instance } = {}
	local n = 0
	local function add(instance: Instance)
		n += 1
		(instance :: any).LayoutOrder = n
		table.insert(list, instance)
	end
	if summary.gold > 0 then
		add(chip(s, 0, "gold", summary.gold, where))
	end
	if (summary.marks or 0) > 0 then
		add(chip(s, 0, "huntmarks", summary.marks or 0, where))
	end
	if (summary.shards or 0) > 0 then
		add(chip(s, 0, "dragon", summary.shards or 0, where))
	end
	if summary.item and not skipItem then
		add(ItemSlot(s, {
			SlotId = `view:reward:{key}:pick`,
			Item = summary.item,
			Size = slotSize,
			TooltipCtx = { hints = false, merchantOpen = false },
			Surface = where,
		}))
	end
	for i, entry in summary.items do
		if Items.get(entry.id) then
			add(ItemSlot(s, {
				SlotId = `view:reward:{key}:{i}`,
				Item = ItemRoll.makeStack(entry.id, entry.n, `reward:{key}:{i}`),
				Size = slotSize,
				TooltipCtx = { hints = false, merchantOpen = false },
				Surface = where,
			}))
		end
	end
	if #list == 0 then
		return nil
	end
	return s:New("Frame")({
		Name = "Chips",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, math.max(32, slotSize)),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
			}),
			list :: any,
		},
	})
end

return RewardSummary
