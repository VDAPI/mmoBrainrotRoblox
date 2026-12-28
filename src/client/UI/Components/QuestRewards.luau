--!strict
-- Quest rewards row (S31, DESIGN §20, §23): EXP and gold as an icon with the number, every item as a small
-- ItemSlot with its tooltip (slot ids "view:quest:<id>:<n>", so a tap shows the tooltip on touch), and the
-- "item to choose" note of side quest arcs (S96: the mount of the stable arc). Used by the quest dialog, the contract board, the journal and the
-- quest section of the world map's NPC cards.
-- Q-dialogi (audit questy/R01 dialogi.md): with `Level` the EXP also reads as a share of that level ("+12% poziomu",
-- Logic/Exp.expToNext); the item to choose (reward.choice) shows the class weapon and armour slots it picks from ("1 z
-- 3"), not a "?".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ClassItems = require(ReplicatedStorage.Shared.Logic.ClassItems)
local Config = require(ReplicatedStorage.Shared.Config)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.ItemSlot)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Mounts = require(ReplicatedStorage.Shared.Data.Mounts)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Id: string, -- quest id (or another unique key, e.g. "daily1")
	Reward: Quests.Reward,
	SlotSize: number?, -- default 40
	ShowTitle: boolean?, -- "Rewards:" in front
	LayoutOrder: number?,
	Position: UDim2?,
	Width: UDim?, -- default the full width; the height follows the content (wraps)
	Surface: Theme.SurfaceName?, -- S135 (default "paper"; legacy dark windows "iron")
	Level: Fusion.UsedAs<number?>?, -- Q-dialogi: the character's level, for the EXP's share of it
}

-- The slots a reward choice picks from (SideQuests.choiceIds: the class weapon first, then armour pieces).
local CHOICE_SLOTS = { "weapon", "armor", "helmet" }

-- Q-dialogi: EXP as a whole percent of the level's requirement nil under one percent or without a requirement.
local function levelShare(exp: number, level: number?): string?
	if not level or exp <= 0 or level >= Config.MaxLevel then
		return nil
	end
	local need = Exp.expToNext(level)
	if need <= 0 then
		return nil
	end
	local pct = math.floor(exp * 100 / need + 0.5)
	return if pct < 1 then nil else tostring(pct)
end

-- Icon and a number (EXP, gold; S35: CurrencyIcon when `iconColor` is nil) or a short note, as tall as the slots
-- so the row lines up.
local function chip(
	scope: Scope,
	order: number,
	icon: string,
	iconColor: Color3?,
	text: Fusion.UsedAs<string>,
	height: number,
	surface: Theme.SurfaceName?
)
	local roles = Theme.surface(surface)
	return scope:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, height),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 4),
			}),
			if iconColor
				then scope:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.fromOffset(20, 20),
					BackgroundTransparency = 1,
					Text = icon,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = iconColor,
				})
				else CurrencyIcon(scope, {
					Currency = icon :: CurrencyIcon.Currency,
					Size = UDim2.fromOffset(20, 20),
					LayoutOrder = 1,
					Surface = surface,
				}),
			scope:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, 20),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = roles.Text,
			}),
		},
	})
end

local function QuestRewards(scope: Scope, props: Props): Instance
	local size = props.SlotSize or 40
	local reward = ClassItems.reward(props.Reward, State.Get({ "character", "class" })) -- what this class really gets
	local surface = props.Surface
	local roles = Theme.surface(surface)
	local children: { Instance } = {}
	local order = 0
	local function add(instance: Instance)
		order += 1
		(instance :: any).LayoutOrder = order
		table.insert(children, instance)
	end
	if props.ShowTitle then
		add(scope:New("TextLabel")({
			Size = UDim2.fromOffset(0, size),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				return `{Text.get(use, "quest.rewards")}:`
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = roles.Heading,
		}))
	end
	if reward.exp > 0 then
		add(chip(
			scope,
			0,
			"exp",
			nil,
			scope:Computed(function(use): string
				local text = Text.get(use, "quest.reward.exp", { exp = Format.number(reward.exp) })
				local share = levelShare(reward.exp, if props.Level ~= nil then use(props.Level) else nil)
				return if share then `{text}  {Text.get(use, "quest.reward.expShare", { pct = share })}` else text
			end),
			size,
			surface
		))
	end
	if reward.gold > 0 then
		add(chip(scope, 0, "gold", nil, Format.number(reward.gold), size, surface))
	end
	-- S134k: the Hunter's Marks of a hunting contract
	if (reward.marks or 0) > 0 then
		add(chip(scope, 0, "huntmarks", nil, Format.number(reward.marks or 0), size, surface))
	end
	-- S159: the Dragon Shards of a daily / weekly set bonus
	if (reward.shards or 0) > 0 then
		add(chip(scope, 0, "dragon", nil, Format.number(reward.shards or 0), size, surface))
	end
	for n, entry in (reward.items or {}) :: { { id: string, n: number } } do
		if Items.get(entry.id) then
			add(ItemSlot(scope, {
				SlotId = `view:quest:{props.Id}:{n}`,
				Item = ItemRoll.makeStack(entry.id, entry.n, `quest:{props.Id}:{n}`),
				Size = size,
				TooltipCtx = { hints = false, merchantOpen = false },
				Surface = surface,
			}))
		end
	end
	if reward.choice then
		-- Q-dialogi: the slots it picks from, then "1 of 3" (the items roll when the quest is done)
		local count = Config.SideQuest.choiceCount
		for i, slot in CHOICE_SLOTS do
			if i > count then
				break
			end
			add(ItemSlot(scope, {
				SlotId = `view:questchoice:{props.Id}:{i}`,
				Item = nil,
				Size = size,
				Placeholder = if i == 1 then "↑" else "⬢",
				PlaceholderArt = UiArt.slot(slot),
				EmptyTooltip = scope:Computed(function(use): string
					return Text.get(use, if i == 1 then "quest.reward.choiceWeapon" else "quest.reward.choiceArmor")
				end),
				Surface = surface,
			}))
		end
		add(chip(
			scope,
			0,
			"",
			roles.Heading,
			scope:Computed(function(use): string
				return Text.get(
					use,
					if reward.choice == "final" then "quest.reward.choiceRareOf" else "quest.reward.choiceOf",
					{ n = count }
				)
			end),
			size,
			surface
		))
	end
	local mountDef = if reward.mount then Mounts.get(reward.mount) else nil
	if mountDef then
		add(chip(
			scope,
			0,
			"»",
			roles.Heading,
			scope:Computed(function(use): string
				return Text.get(use, "quest.reward.mount", { name = Text.get(use, mountDef.nameKey) })
			end),
			size,
			surface
		))
	end
	-- S97: an account cosmetic (the stable arc's and the quest vaelgrath's mount skins)
	local cosmeticDef = if reward.cosmetic then Cosmetics.get(reward.cosmetic) else nil
	if cosmeticDef then
		add(chip(
			scope,
			0,
			cosmeticDef.icon,
			roles.Heading,
			scope:Computed(function(use): string
				return Text.get(use, "quest.reward.cosmetic", { name = Text.get(use, cosmeticDef.nameKey) })
			end),
			size,
			surface
		))
	end
	local width = props.Width or UDim.new(1, 0)
	return scope:New("Frame")({
		Name = "Rewards",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		Size = UDim2.new(width.Scale, width.Offset, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Wraps = true,
				Padding = UDim.new(0, 10),
			}),
			children :: any,
		},
	})
end

return QuestRewards
