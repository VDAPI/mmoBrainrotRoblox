--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md proposal 5, makieta img/nagrody.png; owner: the end of a
-- chapter may hold the screen for a full card of about 5 s that can be skipped): the chapter card. Over a dimmed
-- screen a wooden board (UI/Wood: planks, brass studs, the dark board inside) with "Koniec rozdziału II · Zapomniany
-- Ród", the chapter's headline in large gold type between two ornament rules, the share of a level with its filling
-- EXP bar, the item the player picked (its slot with the tooltip and its name in the rarity's colour), the chapter's
-- title and where to wear it, the rest of the reward as chips, and "Pomiń" with a bar that runs down the card's time.
-- ChapterCardController mounts it after the hand-in's scenes; it builds nothing on its own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Button = require(script.Parent.Parent.Components.Button)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconLabel = require(script.Parent.Parent.Components.IconLabel)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local RewardSummary = require(script.Parent.Parent.Components.RewardSummary)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local Titles = require(ReplicatedStorage.Shared.Logic.Titles)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Wood = require(script.Parent.Parent.Wood)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Card: StoryRewards.Card,
	Phone: boolean,
	Seconds: number,
	Close: () -> (),
}

-- The board's size on PC and its width on a phone (fraction of the screen).
local W = 760
local H = 470
local PHONE_W = 0.96
local PHONE_H = 360
local INSET = 22
local PICK_SLOT = 64

local function line(
	s: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	font: Font,
	size: Fusion.UsedAs<number>,
	color: Color3,
	height: number
): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundTransparency = 1,
		Text = text,
		FontFace = font,
		TextSize = size,
		TextColor3 = color,
		TextStrokeColor3 = Theme.Shade,
		TextStrokeTransparency = 0.55,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

-- Two brass rules with a drawn gem (a turned square) between them.
local function rule(s: Scope, order: number, width: number): Instance
	local function bar(o: number): Instance
		return s:New("Frame")({
			LayoutOrder = o,
			Size = UDim2.fromOffset(width, 2),
			BackgroundColor3 = Theme.Brass.Frame,
			BorderSizePixel = 0,
		})
	end
	return s:New("Frame")({
		Name = "Rule",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 20),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			bar(1),
			s:New("Frame")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(20, 20),
				BackgroundTransparency = 1,
				[Children] = s:New("Frame")({
					Name = "Gem",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromOffset(9, 9),
					Rotation = 45,
					BackgroundColor3 = Theme.Brass.Bright,
					BorderSizePixel = 0,
				}),
			}),
			bar(3),
		},
	})
end

-- The picked item: its slot and its name in the rarity's colour under "Twój wybór".
local function pick(s: Scope, order: number, card: StoryRewards.Card): Instance?
	local item = card.reward.item
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return nil
	end
	return s:New("Frame")({
		Name = "Pick",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, PICK_SLOT),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
			}),
			ItemSlot(s, {
				SlotId = `view:chapter:{card.quest}:pick`,
				Item = item,
				Size = PICK_SLOT,
				LayoutOrder = 1,
				TooltipCtx = { hints = false, merchantOpen = false },
			}),
			s:New("Frame")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, PICK_SLOT),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
					}),
					s:New("TextLabel")({
						LayoutOrder = 1,
						Size = UDim2.fromOffset(0, 22),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = Text.T(s, "story.card.pick"),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					s:New("TextLabel")({
						LayoutOrder = 2,
						Size = UDim2.fromOffset(0, 28),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = ItemText.name(item.id, item.up, item.element),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = ItemText.rarityName(item.rarity, "paper"),
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				},
			}),
		},
	})
end

-- "Tytuł: Łamacz Klątwy" in the title's rarity colour, then where to wear it.
local function titleLine(s: Scope, order: number, card: StoryRewards.Card): Instance?
	local def = if card.title then TitleData.get(card.title) else nil
	if not def then
		return nil
	end
	local titleDef = def
	return s:New("TextLabel")({
		Name = "Title",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 26),
		BackgroundTransparency = 1,
		RichText = true,
		Text = s:Computed(function(use): string
			local name = Titles.decorate(titleDef.rarity, Text.get(use, titleDef.nameKey))
			local hex = Theme.readableHex(titleDef.color, "paper")
			local head = Text.get(use, "story.card.title", { name = `<font color="{hex}"><b>{name}</b></font>` })
			return `{head}  ·  {Text.get(use, "story.card.titleHint")}`
		end),
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
	})
end

local function cosmeticLine(s: Scope, order: number, card: StoryRewards.Card): Instance?
	local def = if card.reward.cosmetic then Cosmetics.get(card.reward.cosmetic) else nil
	if not def then
		return nil
	end
	local cosmetic = def
	return IconLabel(s, {
		Name = "Cosmetic",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 24),
		Align = Enum.HorizontalAlignment.Center,
		Icon = 22,
		Key = UiArt.cosmetic(cosmetic.id),
		Glyph = cosmetic.icon,
		Text = s:Computed(function(use): string
			return Text.get(use, "quest.reward.cosmetic", { name = Text.get(use, cosmetic.nameKey) })
		end),
		Font = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		Color = Theme.Paper.Heading,
	})
end

local function ChapterCard(s: Scope, props: Props): Instance
	local card = props.Card
	local phone = props.Phone
	local width = if phone then 360 else W - 2 * INSET - 2 * Theme.Padding.Large
	local headline = Text.now(`story.card.headline.{card.n}`)
	local rows: { any } = {
		s:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			Padding = UDim.new(0, if phone then 4 else Theme.Padding.Small),
		}),
		s:New("UIPadding")({
			PaddingTop = UDim.new(0, Theme.Padding.Medium),
			PaddingLeft = UDim.new(0, Theme.Padding.Large),
			PaddingRight = UDim.new(0, Theme.Padding.Large),
		}),
		line(
			s,
			1,
			Text.T(s, `story.card.chapter.{card.n}`),
			Theme.Fonts.BodyMedium,
			Theme.TextSize.Small,
			Theme.Brass.Bright,
			22
		),
		rule(s, 2, if phone then 60 else 120),
		line(
			s,
			3,
			Text.T(s, `story.card.headline.{card.n}`),
			Theme.Fonts.Display,
			s:Computed(function(use): number
				local top = if phone then Theme.TextSize.Title else Theme.TextSize.Hero
				return TextMeasure.fitSize(use, headline, Theme.Fonts.Display, top, Theme.TextSize.Large, width)
			end),
			Theme.Brass.Bright,
			if phone then 40 else 72
		),
		rule(s, 4, if phone then 60 else 120),
	}
	local function add(instance: Instance?, order: number)
		if instance then
			(instance :: any).LayoutOrder = order
			table.insert(rows, instance)
		end
	end
	add(RewardSummary.share(s, card.reward, 5, Theme.TextSize.Title, if phone then 120 else 260, "paper"), 5)
	add(pick(s, 6, card), 6)
	add(titleLine(s, 7, card), 7)
	add(RewardSummary.chips(s, card.reward, `chapter{card.n}`, 8, 40, true, "paper"), 8)
	add(cosmeticLine(s, 9, card), 9)

	-- the time left: a brass bar that runs down, and "Pomiń"
	local timeBar = s:New("Frame")({
		Name = "Time",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Brass.Bright,
		BorderSizePixel = 0,
		[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
	})
	task.defer(function()
		if timeBar.Parent then
			TweenService
				:Create(
					timeBar,
					TweenInfo.new(props.Seconds, Enum.EasingStyle.Linear),
					{ Size = UDim2.fromScale(0, 1) }
				)
				:Play()
		end
	end)
	local footer = s:New("Frame")({
		Name = "Footer",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -Theme.Padding.Small),
		Size = UDim2.new(1, -2 * Theme.Padding.Large, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("Frame")({
				Name = "Track",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0, 0.5),
				Size = UDim2.new(1, -150, 0, 6),
				BackgroundColor3 = Theme.Resource.Track,
				BorderSizePixel = 0,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					timeBar,
				},
			}),
			Button(s, {
				Name = "Skip",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.fromScale(1, 0.5),
				Text = Text.T(s, "story.card.skip"),
				Variant = "primary",
				Size = UDim2.fromOffset(132, Theme.Size.MinTouch),
				TextSize = Theme.TextSize.Small,
				OnClick = props.Close,
			}),
		},
	})

	local scale = s:New("UIScale")({ Scale = 0.88 })
	local size = if phone then UDim2.new(PHONE_W, 0, 0, PHONE_H) else UDim2.fromOffset(W, H)
	local frame = s:New("Frame")({
		Name = "Frame",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = size,
		BackgroundColor3 = Wood.SEAM, -- shows in the seams of the frame's planks
		BorderSizePixel = 0,
		Active = true,
		[Children] = {
			scale,
			s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thick,
				Color = Theme.Mark.Story,
			}),
			-- HUD R02 merge: the wooden frame of UI/Wood (planks, stiles, fittings; the atlas picture once uploaded)
			Wood.frame(s, {
				Header = INSET,
				Bottom = INSET + Theme.Size.MinTouch,
				Inset = INSET,
				Compact = phone,
				ZIndex = 1,
				FittingZIndex = 3,
			}) :: any,
			(function(): Instance
				local board = Wood.board(s, {
					Top = INSET,
					Inset = INSET,
					Bottom = INSET + Theme.Size.MinTouch,
					ZIndex = 2,
				})
				local body = s:New("Frame")({
					Name = "Body",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					ClipsDescendants = true,
					[Children] = rows,
				})
				body.Parent = board
				return board
			end)(),
			footer,
		} :: any,
	})
	local shade = s:New("Frame")({
		Name = "ChapterCard",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = 1,
		Active = true,
		[Children] = { frame },
	})
	task.defer(function()
		if shade.Parent then
			TweenService:Create(shade, TweenInfo.new(0.35), { BackgroundTransparency = 0.35 }):Play()
			TweenService
				:Create(scale, TweenInfo.new(0.45, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
				:Play()
		end
	end)
	return shade
end

return ChapterCard
