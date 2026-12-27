--!strict
-- The notice board (DESIGN §20; owner 2026-12-15, audit R01 powtarzalne and its mock-up img/powtarzalne.png). Three
-- tabs with their counts: "Today 2/4" (the daily notices), "Week 1/3" (the weekly notices and the boss hunt) and
-- "Hunts ● 2" (the hunting contracts: counts, "Accept all" / "Hand in all" and the active ones). Under the tabs one
-- status line: the set's progress, the account's one series of days (Logic/DayStreak: this week's days, the
-- protection left, the rule behind an (i)) and the time to the new set. The cards say their goal in the title
-- ("Wolves 12/12"), where under it, a bar, the difficulty (●●○) and one reward line (the whole reward behind the
-- card's (i)), and one button: "Collect" once done, "Swap" while today's free swap is left. Beside the cards (under
-- them on a phone) the set's chest with the series' milestones (Data/Quests/Daily.STREAK_MILESTONES) and "Today's
-- route" (Logic/DayRoute: the hunting ground where most open goals meet, "Show on map"). At the bottom: every board
-- takes the notices back (Data/Npcs.boards), and the Hunter's Marks.
-- Merged with powroty/dzienne (2026-12-15, "3 z 5 + Skrzynia dnia"): this is the one window of the daily and weekly
-- contracts, opened at any board and anywhere as the journal's "Ogłoszenia" tab and
-- inside the journal (`Hunts` false: no hunting tab there). The set offers Daily.OFFER / Weekly.OFFER notices and any
-- PER_DAY / PER_WEEK of them pay the moment they are done (the tab counts the paid ones, "Today 2/3"); after that the
-- rest stop counting (greyed, "Outside the set"). "Collect" only for a done notice the backpack had no room for. "Swap":
-- Daily.REROLLS a day anywhere, REROLLS_BOARD at a board; the week Weekly.REROLLS. The chest opens with one click
-- anywhere (DailyChest / WeeklyChest), its tier by the series' day (Dailies.chestDay: wooden, iron, gold). A character
-- that gains no EXP (level cap, the Monk's freeze) sees the gold it gets instead (Dailies.payout).
-- Earlier history (S98 weekly tab, S99/S134k hunting block, S159 sets, owner 2026-10-21 / 11-10 / 11-11 / 12-07 layout
-- passes): docs/SESJE.md; this file replaced that layout as a whole.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local ContractActions = require(script.Parent.Parent.ContractActions)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local DayRoute = require(ReplicatedStorage.Shared.Logic.DayRoute)
local DayStreak = require(ReplicatedStorage.Shared.Logic.DayStreak)
local Device = require(script.Parent.Parent.Device)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local NpcPresence = require(script.Parent.Parent.NpcPresence)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local QuestText = require(script.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- The focus of the world map "Show on map" asks for (NavTarget.Focus).
export type MapFocus = { map: string?, x: number?, z: number?, zoom: number?, card: { kind: string, id: string }? }

export type Props = {
	Tracked: Fusion.Value<boolean>?,
	Focus: Fusion.Value<QuestTrack.Focus>?,
	Track: ((focus: QuestTrack.Focus) -> ())?,
	OpenMap: ((focus: MapFocus) -> ())?, -- owner 2026-12-15: "Show on map" of today's route
	-- powroty merge: the selected tab ("daily" | "weekly" | "hunt"), kept by QuestController between openings
	Tab: Fusion.Value<string>?,
	Hunts: boolean?, -- false: no hunting tab (the journal has its own)
}

-- Layout: Logic/WorldLayout.questBoard (the NPC window is 1080 x 700 on PC, a touch screen gives it the whole screen).
local GAP = WorldLayout.BOARD.gap
local BUTTON_W = 120
local REROLL_W = 104 -- the quiet "swap" button leaves the reward row its room

-- A picture per notice kind (look only), "★" while its sheet is not there.
local ICONS: { [string]: string } = {
	hunt = UiArt.hudIcon("hunt"),
	prey = UiArt.hudIcon("crest_animal"),
	elites = UiArt.mapIcon("elite"),
	elite2 = UiArt.mapIcon("lair"),
	cave = UiArt.hudIcon("cave"),
	boss = UiArt.hudIcon("md_boss"),
	event = UiArt.hudIcon("md_event"),
	herbs = UiArt.hudIcon("herb"),
	gather = UiArt.hudIcon("herb"),
	ore = UiArt.hudIcon("mining"),
	fish = UiArt.hudIcon("fishing"),
	upgrade = UiArt.hudIcon("upgrade"),
	dismantle = UiArt.hudIcon("craft"),
	handin = UiArt.hudIcon("parcel"),
	duels = UiArt.hudIcon("pvp"),
	contract = UiArt.hudIcon("target"),
}

local GREEN = Theme.Paper.Success
local MUTED = Theme.Paper.TextMuted

-- Runs a board action and shows its error.
local function act(fn: () -> (boolean, string?), after: (() -> ())?)
	task.spawn(function()
		local ok, err = fn()
		if not ok then
			NetCall.fail(err)
		elseif after then
			after()
		end
	end)
end

-- A plain one-line label (props override the defaults).
local function label(s: Scope, props: { [any]: any }): Instance
	local base: { [any]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for k, v in props do
		base[k] = v
	end
	return s:New("TextLabel")(base)
end

-- A raised panel with round corners and `children`.
local function panel(s: Scope, props: { [any]: any }, children: { any }): Instance
	local base: { [any]: any } = {
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
	}
	for k, v in props do
		base[k] = v
	end
	local all: { any } = { s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) }
	for _, child in children do
		table.insert(all, child)
	end
	base[Children] = all :: any
	return s:New("Frame")(base)
end

local function padding(s: Scope, top: number): Instance
	return s:New("UIPadding")({
		PaddingLeft = UDim.new(0, 12),
		PaddingRight = UDim.new(0, 12),
		PaddingTop = UDim.new(0, top),
		PaddingBottom = UDim.new(0, 12),
	})
end

-- "●●○" of a difficulty tier.
local function dots(tier: number): string
	return string.rep("●", tier) .. string.rep("○", 3 - tier)
end

-- The goal's short name for a title or a chip: the monster kind of a prey, else the template's word.
local function goalName(use: Fusion.Use, template: string?, objective: any): string
	local def = if type(objective) == "table" and objective.monster then Monsters.get(objective.monster) else nil
	if def then
		return Text.get(use, def.nameKeys.normal)
	end
	return Text.get(use, `board.goal.{template or "hunt"}`)
end

-- Where a goal is done: the area of a prey, "Lv 25+, any ground" for a hunt, else the template's place.
local function goalWhere(use: Fusion.Use, template: string?, objective: any): string
	local area = if objective.area then Areas.areaById(objective.area) else nil
	if area then
		return Text.get(use, area.nameKey)
	end
	if objective.lvMin and objective.type == "kill" then
		return Text.get(use, "board.where.level", { level = objective.lvMin })
	end
	return Text.get(use, `board.where.{template or "hunt"}`)
end

-- The card's (i): the full objective and the whole reward.
local function rewardInfo(use: Fusion.Use, objective: any, have: number, reward: Quests.Reward): string
	local items: { string } = {}
	for _, item in (reward.items or {}) :: { { id: string, n: number } } do
		table.insert(items, `{item.n}× {ItemText.name(item.id)}`)
	end
	local text = QuestText.objective(use, objective, have)
		.. "\n"
		.. Text.get(use, "board.rewardInfo", { exp = reward.exp, gold = reward.gold, marks = reward.marks or 0 })
	if #items > 0 then
		text ..= `, {table.concat(items, ", ")}`
	end
	return text
end

-- A currency's picture and its number ("◈ 2"), as wide as they are.
local function amount(s: Scope, use: Fusion.Use, order: number, currency: CurrencyIcon.Currency, n: number): Instance
	local text = Format.number(n)
	return s:New("Frame")({
		Name = currency,
		LayoutOrder = order,
		Size = UDim2.fromOffset(
			24 + TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small),
			Theme.TextSize.Large
		),
		BackgroundTransparency = 1,
		[Children] = {
			CurrencyIcon(s, {
				Currency = currency,
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0, 0.5),
				Size = UDim2.fromOffset(20, 20),
			}),
			label(s, {
				Position = UDim2.fromOffset(24, 0),
				Size = UDim2.new(1, -24, 1, 0),
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextTruncate = Enum.TextTruncate.None,
			}),
		},
	})
end

-- A short word of a reward row, as wide as it is.
local function word(s: Scope, use: Fusion.Use, order: number, text: string, color: Color3?): Instance
	return label(s, {
		LayoutOrder = order,
		Size = UDim2.fromOffset(
			TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small),
			Theme.TextSize.Large
		),
		Text = text,
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = color,
		TextTruncate = Enum.TextTruncate.None,
	})
end

local function rewardRow(s: Scope, props: { [any]: any }, parts: { any }): Instance
	local all: { any } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 8),
		}),
	}
	for _, part in parts do
		table.insert(all, part)
	end
	local base: { [any]: any } = { Name = "Reward", BackgroundTransparency = 1, [Children] = all }
	for k, v in props do
		base[k] = v
	end
	return s:New("Frame")(base)
end

type ChestReward = { reward: Quests.Reward, shards: boolean, need: number, day: number }

-- What a chest gives as a row's parts: EXP (gold without EXP to gain), marks, Dragon Shards, items in slots of `side`.
local function chestGives(s: Scope, use: Fusion.Use, t: string, chest: ChestReward, side: number): { any }
	local reward = chest.reward
	local gives: { any } = {
		word(
			s,
			use,
			1,
			if reward.exp > 0
				then Text.get(use, "board.rewardExp", { exp = math.floor(reward.exp / chest.need * 100 + 0.5) })
				else Text.get(use, "board.rewardGold", { gold = reward.gold })
		),
	}
	if (reward.marks or 0) > 0 then
		table.insert(gives, amount(s, use, 2, "huntmarks", reward.marks or 0))
	end
	if chest.shards then
		table.insert(gives, amount(s, use, 3, "dragon", reward.shards or 0))
	end
	for n, item in (reward.items or {}) :: { { id: string, n: number } } do
		table.insert(
			gives,
			ItemSlot(s, {
				SlotId = `view:boardchest:{t}:{n}:{side}`,
				LayoutOrder = 3 + n,
				Item = ItemRoll.makeStack(item.id, item.n, `boardchest:{t}:{n}`),
				Size = side,
				TooltipCtx = { hints = false, merchantOpen = false },
			})
		)
	end
	return gives
end

type Card = {
	id: string,
	order: number,
	icon: string,
	title: string,
	sub: string,
	have: number,
	need: number,
	claimed: boolean,
	tier: number?,
	reward: string, -- one short word ("+6% EXP")
	marks: number?, -- the Hunter's Marks beside it
	info: string,
	claim: (() -> (boolean, string?))?,
	reroll: (() -> ())?,
	locked: boolean?, -- powroty: the set is complete, this open notice no longer counts
	touch: boolean,
}

local function card(s: Scope, use: Fusion.Use, c: Card): Instance
	local done = c.have >= c.need
	local ready = done and not c.claimed and c.claim ~= nil
	local buttonH = if c.touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	local button: Instance? = nil
	local claim = c.claim
	if claim and ((done and not c.locked) or c.claimed) then
		button = Button(s, {
			AnchorPoint = Vector2.new(1, 1),
			Position = UDim2.fromScale(1, 1),
			Size = UDim2.fromOffset(BUTTON_W, buttonH),
			Variant = "primary",
			-- "✓ Odebrano" like the season pass
			Text = Text.get(use, if c.claimed then "quest.claimedButton" else "quest.claim"),
			Disabled = c.claimed,
			OnClick = function()
				act(claim)
			end,
		})
	elseif c.reroll then
		button = LeadIcon(
			s,
			Button(s, {
				Name = "Reroll",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.fromScale(1, 1),
				Size = UDim2.fromOffset(REROLL_W, buttonH),
				Variant = "ghost",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, "quest.reroll"),
				OnClick = c.reroll,
			}),
			{ Key = UiArt.hudIcon("swap"), Glyph = "⇄", Side = 20 }
		)
	end
	local fill = if c.need > 0 then math.clamp(c.have / c.need, 0, 1) else 0
	local pad = 6
	local titleH = 28
	local subTop = 28
	-- a phone's lower card: the counter clear of the tall "Swap" under it
	local barTop = if c.touch then 46 else 54
	local counterSize = if c.touch then Theme.TextSize.Small else Theme.TextSize.Body
	local titleColor = if c.claimed or c.locked then MUTED else Theme.Paper.Heading
	local counter = `{math.min(c.have, c.need)}/{c.need}`
	local counterW = TextMeasure.width(use, counter, Theme.Fonts.BodyBold, counterSize)
	local parts: { any } = {}
	if c.tier then
		table.insert(parts, word(s, use, 1, dots(c.tier), Theme.Brass.Bright))
	end
	if c.reward ~= "" then
		table.insert(parts, word(s, use, 2, c.reward, if c.locked then MUTED else nil))
	end
	if (c.marks or 0) > 0 then
		table.insert(parts, amount(s, use, 3, "huntmarks", c.marks or 0))
	end
	local root = panel(s, {
		Name = c.id,
		LayoutOrder = c.order,
		BackgroundTransparency = if c.claimed or c.locked then 0.55 else 0.2,
	}, {
		-- a card ready to collect is framed green (the only green on the board besides the bar)
		s:New("UIStroke")({
			Color = if ready then GREEN else Theme.Paper.Rule,
			Thickness = if ready then 2 else 1,
			Transparency = if ready then 0 else 0.3,
		}),
		s:New("UIPadding")({
			PaddingLeft = UDim.new(0, 12),
			PaddingRight = UDim.new(0, 12),
			PaddingTop = UDim.new(0, pad),
			PaddingBottom = UDim.new(0, pad),
		}),
		panel(s, {
			Size = UDim2.fromOffset(titleH, titleH),
			BackgroundColor3 = Theme.Paper.Sunken,
			BackgroundTransparency = 0,
		}, {
			s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 1, Transparency = 0.4 }),
			ArtIcon(s, {
				Key = c.icon,
				Glyph = "★",
				GlyphColor = Theme.Paper.Heading,
				Size = UDim2.fromScale(1, 1),
				Transparency = if c.claimed or c.locked then 0.5 else 0,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
		}),
		-- the goal in the title, its counter at the bar's end (never cut)
		label(s, {
			Position = UDim2.fromOffset(titleH + 10, 0),
			Size = UDim2.new(1, -(titleH + 10), 0, titleH),
			Text = c.title,
			FontFace = Theme.Fonts.Display,
			TextScaled = true,
			TextColor3 = titleColor,
			[Children] = s:New("UITextSizeConstraint")({
				MinTextSize = Theme.TextSize.Small,
				MaxTextSize = Theme.TextSize.Body,
			}),
		}),
		label(s, {
			Position = UDim2.fromOffset(titleH + 10, subTop),
			Size = UDim2.new(1, -(titleH + 10 + if c.touch then counterW + 8 else 0), 0, 20),
			Text = c.sub,
			TextColor3 = MUTED,
		}),
		label(s, {
			Name = "Counter",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, 0, 0, barTop - 7),
			Size = UDim2.fromOffset(counterW, 22),
			Text = counter,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = counterSize,
			TextColor3 = if done then GREEN else titleColor,
			TextXAlignment = Enum.TextXAlignment.Right,
			TextTruncate = Enum.TextTruncate.None,
		}),
		s:New("Frame")({
			Position = UDim2.fromOffset(0, barTop),
			Size = UDim2.new(1, -(counterW + 10), 0, 8),
			BackgroundColor3 = Theme.Paper.Sunken,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				s:New("Frame")({
					Size = UDim2.fromScale(fill, 1),
					BackgroundColor3 = if done then GREEN else Theme.Brass.Line,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}),
			},
		}),
		-- the difficulty and one reward line, the one button at the right
		rewardRow(s, {
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.new(
				1,
				-(if not button then 0 elseif c.reroll and not (done and claim) then REROLL_W + 4 else BUTTON_W + 8),
				0,
				buttonH
			),
		}, parts),
		button :: any,
	})
	-- the full goal and the whole reward on hover (a long press on touch): one "i" stands at the board's top
	Tooltip.attach(s, root :: any, c.info)
	return root
end

local function QuestBoard(scope: Scope, props: Props?): Fusion.Child
	local p: Props = props or {}
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local dayStreak = State.Value({ "account", "dayStreak" })
	local dailiesState = State.Value({ "account", "dailies" })
	local class = State.Value({ "character", "class" })
	local frozen = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local tab: Fusion.Value<string> = p.Tab or (scope:Value("daily") :: any)
	local hunts = p.Hunts ~= false
	if not hunts and Fusion.peek(tab) == "hunt" then
		tab:set("daily")
	end
	local now = scope:Value(Clock.now())
	local layout = scope:Computed(function(use): WorldLayout.QuestBoard
		local device: WorldLayout.Device = WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact))
		return WorldLayout.questBoard(WorldLayout.CHROME, device)
	end)
	local phone = scope:Computed(function(use): boolean
		return use(layout).side == 0
	end)
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator > 1 then
				accumulator = 0
				now:set(Clock.now())
			end
		end)
	)

	-- the account's one series (a save that never counted a day there reads the old streak of full sets)
	local series = scope:Computed(function(use): DayStreak.State
		local today = Time.dayNumber(use(now))
		return Dailies.series({ dayStreak = use(dayStreak), dailies = use(dailiesState) }, today)
	end)

	-- powroty: the notices that pay a period (3 of the 5 offered)
	local function needOf(key: string): number
		return if key == "weekly" then Quests.Weekly.PER_WEEK else Quests.Daily.PER_DAY
	end
	local function setCount(use: Fusion.Use, key: string): Dailies.SetProgress
		local q = use(quests)
		local period = if type(q) == "table" then q[key] else nil
		return Dailies.progress(if type(period) == "table" then period.list else nil, needOf(key))
	end

	-- no EXP to gain (the level cap, the Monk's freeze): the rewards show their gold (Dailies.payout)
	local noExp = scope:Computed(function(use): boolean
		local lvl = use(level) or 1
		return lvl >= Config.MaxLevel or ExpFreeze.isFrozen(use(frozen), use(frozenUntil), use(now))
	end)
	-- standing at a notice board (Data/Npcs.boards): the second swap of the day
	local atBoard = scope:Computed(function(use): boolean
		local npc = use(NpcPresence.Current)
		return type(npc) == "string" and table.find(Npcs.boards, npc) ~= nil
	end)

	-- what a period's chest gives now, and whether its Dragon Shards are still to be had
	-- powroty: the daily chest's tier and EXP follow the series' day (wooden 1-4, iron 5-6, gold 7)
	local function chestReward(use: Fusion.Use, t: string, period: any): ChestReward
		local lvl = use(level) or 1
		local today = Time.dayNumber(use(now))
		local legacy = Dailies.sanitize(use(dailiesState))
		local day = Dailies.chestDay(use(series), today)
		local base = if t == "weekly" then Quests.Weekly.bonus(lvl) else Quests.Daily.bonus(lvl, day, use(class))
		local shardsDue = if t == "weekly"
			then Dailies.weekShardsDue(legacy, period.week or 0, lvl)
			else Dailies.dayShardsDue(legacy, today, lvl)
		return {
			reward = Dailies.payout(base, lvl, use(noExp), true),
			shards = shardsDue,
			need = math.max(1, Exp.expToNext(lvl)),
			day = day,
		}
	end

	-- Tabs with their counts --------------------------------------------------------------------------------------
	local tabList: { any } = {
		{
			id = "daily",
			label = Text.T(scope, "board.tab.today"),
		},
		{
			id = "weekly",
			label = Text.T(scope, "board.tab.week"),
		},
	}
	if hunts then
		table.insert(tabList, {
			id = "hunt",
			label = Text.T(scope, "board.tab.hunt"),
			count = scope:Computed(function(use): number?
				return #Contracts.complete(Contracts.stateOf(use(quests)))
			end),
		})
	end
	local tabs = Tabs(scope, {
		Selected = tab,
		Tabs = tabList,
		Size = UDim2.new(1, 0, 0, Theme.Size.TabHeight),
	})

	-- Status line: the set, the series, the time to the new set ----------------------------------------------------
	local statusLeft = scope:Computed(function(use): string
		local t = use(tab)
		if t == "hunt" then
			local state = Contracts.stateOf(use(quests))
			return Text.get(
				use,
				"board.set.hunt",
				{ done = Contracts.doneCount(state), total = Quests.Contracts.MAX_LEVEL }
			)
		end
		local pr = setCount(use, t)
		local pips = ""
		for i = 1, pr.need do
			local color = if i <= pr.claimed then GREEN else MUTED
			pips ..= `<font color="{Theme.hex(color)}">■</font> `
		end
		local key = if t == "weekly" then "board.set.week" else "board.set.today"
		-- the squares are the count (a full one is a finished notice)
		return `{Text.get(use, key, { total = pr.need, offer = pr.total })}  {pips}`
	end)
	-- the series in short, and this week's days with the protection (behind the "i")
	local function streakOf(use: Fusion.Use): (string, string)
		local today = Time.dayNumber(use(now))
		local s = use(series)
		local count = DayStreak.current(s, today)
		local head = if count > 0
			then Text.get(use, "board.streak", { n = count })
			else Text.get(use, "board.streakNone")
		-- this week's days of the series, Monday first; today in brackets until it counts
		local monday = today - ((today + 3) % 7)
		local first = if s.last > 0 and count > 0 then s.last - s.count + 1 else math.huge
		local boxes = ""
		for d = 0, 6 do
			local day = monday + d
			local letter = Text.get(use, `board.day.{d + 1}`)
			local counted = day >= first and day <= s.last
			local color = if counted then Theme.Brass.Bright elseif day == today then Theme.Paper.Heading else MUTED
			local mark = if day == today and not counted then `[{letter}]` else letter
			boxes ..= `<font color="{Theme.hex(color)}">{mark}</font> `
		end
		local shield = Text.get(use, "board.shield", { n = DayStreak.shields(s, today) })
		return `<b>{head}</b>`, `{boxes} · {shield}`
	end
	local streakLine = scope:Computed(function(use): string
		return (streakOf(use))
	end)
	local statusRight = scope:Computed(function(use): string
		local t = use(now)
		local which = use(tab)
		local gap = if use(phone) then " " else "\n"
		if which == "weekly" then
			local days, hours = Time.split(Time.weekStart(Time.weekNumber(t) + 1) - t)
			local left = Text.get(use, "board.newInWeek", { days = days, hours = hours })
			return `{Text.get(use, "board.newIn")}{gap}<b>{left}</b>`
		elseif which == "hunt" then
			return Text.get(use, "board.marks", { n = Contracts.stateOf(use(quests)).marks })
		end
		local today = Time.dayNumber(t)
		return `{Text.get(use, "board.newIn")}{gap}<b>{Time.format((today + 1) * 86400 - t)}</b>`
	end)
	-- a phone: the chest (its card lies under the notices) in the strip, a button once the set is done
	local phoneChest = scope:Computed(function(use, s: Scope): Instance?
		local t = use(tab)
		local q = use(quests)
		local period = if type(q) == "table" then q[t] else nil
		if not use(phone) or t == "hunt" or type(period) ~= "table" then
			return nil
		end
		local due = Dailies.bonusDue(period, needOf(t))
		if due then
			return Button(s, {
				Name = "PhoneChest",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, 8, 0.5, 0),
				Size = UDim2.fromOffset(210, Theme.Size.MinTouch),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, "board.chest.open"),
				OnClick = function()
					act(function()
						return Net.Invoke(if t == "weekly" then "WeeklyChest" else "DailyChest")
					end)
				end,
			})
		end
		local parts: { any } = {}
		if period.bonus == true then
			table.insert(parts, word(s, use, 0, Text.get(use, "board.chest.taken"), GREEN))
		else
			table.insert(parts, word(s, use, 0, Text.get(use, "board.chest.gives"), MUTED))
			for _, give in chestGives(s, use, t, chestReward(use, t, period), 34) do
				table.insert(parts, give)
			end
		end
		local row = rewardRow(s, {
			Name = "PhoneChest",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = UDim2.fromScale(0.5, 1),
		}, parts)
		local list = row:FindFirstChildOfClass("UIListLayout")
		if list then
			list.HorizontalAlignment = Enum.HorizontalAlignment.Right
		end
		return row
	end)
	local status = panel(scope, {
		Position = UDim2.fromOffset(0, Theme.Size.TabHeight + 4),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(layout).status)
		end),
	}, {
		scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1, Transparency = 0.3 }),
		scope:New("UIPadding")({
			PaddingLeft = UDim.new(0, 14),
			PaddingRight = UDim.new(0, 14),
			PaddingTop = UDim.new(0, 4),
			PaddingBottom = UDim.new(0, 4),
		}),
		label(scope, {
			Size = scope:Computed(function(use): UDim2
				return if use(tab) == "hunt"
					then UDim2.fromScale(0.6, 1)
					elseif use(phone) then UDim2.new(0.29, 0, 1, 0)
					else UDim2.new(0, 250, 1, 0)
			end),
			RichText = true,
			TextWrapped = true,
			TextTruncate = Enum.TextTruncate.None,
			Text = statusLeft,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Heading,
		}),
		-- the series (not on the hunting tab: it is the notices' rule)
		scope:New("Frame")({
			Visible = scope:Computed(function(use): boolean
				return use(tab) ~= "hunt"
			end),
			Position = scope:Computed(function(use): UDim2
				return if use(phone) then UDim2.fromScale(0.29, 0) else UDim2.fromOffset(260, 0)
			end),
			Size = scope:Computed(function(use): UDim2
				return if use(phone) then UDim2.fromScale(0.21, 1) else UDim2.new(1, -(260 + 190), 1, 0)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				label(scope, {
					LayoutOrder = 1,
					AutomaticSize = Enum.AutomaticSize.X,
					Size = UDim2.fromScale(0, 1),
					RichText = true,
					TextTruncate = Enum.TextTruncate.None,
					TextColor3 = Theme.Brass.Bright,
					Text = streakLine,
				}),
				InfoTip.new(scope, {
					Text = scope:Computed(function(use): string
						-- the rules of the notices, once a line under the board
						local rules = Text.get(use, "board.footer", { board = Quests.Daily.REROLLS_BOARD })
						local streak = Text.get(use, "board.streakInfo", {
							milestones = table.concat(Quests.Daily.STREAK_MILESTONES, ", "),
						})
						local _, week = streakOf(use)
						-- a phone's strip has the chest where the time to the new set stands
						local time = if use(phone) then `{use(statusRight)}\n` else ""
						return `{time}{week}\n{streak}\n\n{rules}`
					end),
					LayoutOrder = 2,
				}),
			},
		}),
		label(scope, {
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = scope:Computed(function(use): UDim2
				return if use(phone) then UDim2.new(0.3, 0, 1, 0) else UDim2.new(0, 180, 1, 0)
			end),
			RichText = true,
			TextWrapped = true,
			TextTruncate = Enum.TextTruncate.None,
			Text = statusRight,
			Visible = scope:Computed(function(use): boolean
				return not use(phone) or use(tab) == "hunt"
			end),
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = MUTED,
		}),
		phoneChest :: any,
	})

	-- Cards -----------------------------------------------------------------------------------------------------------
	local cards = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local lvl = use(level) or 1
		local touch = use(Device.Touch) == true
		local q = use(quests)
		if type(q) ~= "table" then
			return out
		end
		local need = math.max(1, Exp.expToNext(lvl))
		local function pct(exp: number): number
			return math.floor(exp / need * 100 + 0.5)
		end
		local t = use(tab)
		if t == "daily" or t == "weekly" then
			local period = q[t]
			if type(period) ~= "table" then
				return out
			end
			local weekly = t == "weekly"
			local n = needOf(t)
			local list = period.list or {}
			local paidAll = Dailies.progress(list, n).claimed >= n
			local locked = Dailies.locked(list, n)
			local limit = if weekly
				then Quests.Weekly.REROLLS
				elseif use(atBoard) then Quests.Daily.REROLLS_BOARD
				else Quests.Daily.REROLLS
			local frozenNow = use(noExp)
			local lineOf = function(reward: Quests.Reward): string
				if frozenNow then
					return Text.get(use, "board.rewardGold", { gold = reward.gold })
				end
				return Text.get(use, "board.rewardExp", { exp = pct(reward.exp) })
			end
			for i, entry in list do
				local o = entry.objective
				local done = entry.progress >= o.n
				local base = if weekly
					then Quests.Weekly.reward(lvl, use(class))
					else Quests.Daily.reward(lvl, entry.template)
				local reward = Dailies.payout(base, lvl, frozenNow)
				-- done but not paid (the backpack had no room) while the set still has a place: "Collect"
				local waiting = done and not entry.claimed and not paidAll
				local out_ = locked and not entry.claimed and not waiting
				local canReroll = Dailies.canReroll(period, i, limit, n)
				local remote = if weekly then "WeeklyClaim" else "DailyClaim"
				local swapRemote = if weekly then "WeeklyReroll" else "DailyReroll"
				table.insert(
					out,
					card(s, use, {
						id = `{t}{i}`,
						order = i,
						icon = ICONS[entry.template] or UiArt.hudIcon("star"),
						title = goalName(use, entry.template, o),
						sub = goalWhere(use, entry.template, o),
						have = entry.progress,
						need = o.n,
						claimed = entry.claimed == true,
						locked = out_,
						tier = if weekly or out_ then nil else Quests.Daily.tierOf(entry.template),
						reward = if out_ then Text.get(use, "board.outOfSet") else lineOf(reward),
						marks = if out_ then nil else reward.marks,
						info = rewardInfo(use, o, entry.progress, reward),
						touch = touch,
						-- paid the moment it is done; "Collect" only for one the backpack had no room for
						claim = if entry.claimed or waiting
							then function()
								return Net.Invoke(remote, i)
							end
							else nil,
						reroll = if canReroll
							then function()
								act(function()
									return Net.Invoke(swapRemote, i)
								end, function()
									local nowId = State.Get({ "character", "quests", t, "list", i, "template" })
									if type(nowId) == "string" then
										Toast.push(
											Text.now("quest.reroll.ok", { title = Text.now(`{t}.{nowId}.title`) }),
											"success"
										)
									end
								end)
							end
							else nil,
					})
				)
			end
			-- the week's boss hunt (apart from the set)
			local boss = if t == "weekly" then period.boss else nil
			if type(boss) == "table" then
				local wins = Quests.Weekly.bossContract.n
				local def = Bosses.get(boss.boss)
				local bossName = if def then Text.get(use, def.nameKey) else "?"
				local reward = Dailies.payout(Quests.Weekly.bossReward(lvl, use(class)), lvl, use(noExp))
				table.insert(
					out,
					card(s, use, {
						id = "bossContract",
						order = 100,
						icon = ICONS.boss,
						title = bossName,
						sub = Text.get(use, "board.bossHunt"),
						have = boss.progress,
						need = wins,
						claimed = boss.claimed == true,
						reward = if use(noExp)
							then Text.get(use, "board.rewardGold", { gold = reward.gold })
							else Text.get(use, "board.rewardExp", { exp = pct(reward.exp) }),
						info = Text.get(use, "quest.bossContract.text", { boss = bossName, n = wins })
							.. "\n"
							.. Text.get(use, "board.rewardInfo", { exp = reward.exp, gold = reward.gold, marks = 0 }),
						touch = touch,
						-- paid the moment the last win is in; "Collect" only when the backpack had no room
						claim = function()
							return Net.Invoke("BossContractClaim")
						end,
					})
				)
			end
			return out
		end
		-- the active hunting contracts ("Hand in all" is in the side column)
		local state = Contracts.stateOf(q)
		for i, taken in QuestText.contractOrder(state, nil) do
			local contract = taken.contract
			local o = contract.objectives[1]
			local have = taken.entry.progress[1] or 0
			local area = Areas.areaById(contract.area)
			table.insert(
				out,
				card(s, use, {
					id = `contract{contract.level}`,
					order = i,
					icon = ICONS.contract,
					title = goalName(use, nil, o),
					sub = Text.get(use, "board.contractSub", {
						n = contract.level,
						area = if area then Text.get(use, area.nameKey) else "?",
					}),
					have = have,
					need = o.n,
					claimed = false,
					reward = "",
					marks = contract.reward.marks,
					info = QuestText.contractObjective(function(key: string, args: { [string]: any }?): string
						return Text.get(use, key, args)
					end, contract, have),
					touch = touch,
				})
			)
		end
		return out
	end)

	-- Side column: the chest (or the hunting counts) and today's route ------------------------------------------------
	local routeCard = scope:Computed(function(use, s: Scope): Instance
		local route = DayRoute.of(use(quests), use(level) or 1)
		-- the goals by name stand first behind the "i" (each has its card already)
		local words: { string } = {}
		local goals: { any } = if route then route.goals else {}
		for _, goal in goals do
			table.insert(
				words,
				if goal.source == "contract"
					then Text.get(use, "board.route.contract", { n = goal.index })
					else goalName(use, goal.template, goal.objective)
			)
		end
		local info = Text.get(use, "board.route.info")
		local children: { any } = {
			padding(s, 10),
			s:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1, Transparency = 0.3 }),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			s:New("Frame")({
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 28),
				BackgroundTransparency = 1,
				[Children] = {
					label(s, {
						Size = UDim2.new(1, -28, 1, 0),
						Text = Text.get(use, "board.route.title"),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
					}),
					InfoTip.new(s, {
						Text = if #words > 0 then `{table.concat(words, ", ")}\n\n{info}` else info,
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
					}),
				},
			}),
		}
		local area = if route then Areas.areaById(route.area) else nil
		if not route or not area then
			table.insert(
				children,
				label(s, {
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, 22),
					Text = Text.get(use, "board.route.none"),
					TextColor3 = MUTED,
				})
			)
		else
			table.insert(
				children,
				label(s, {
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, 22),
					Text = `{Text.get(use, area.nameKey)} · {Text.get(use, "board.route.goals", { n = #route.goals })}`,
					FontFace = Theme.Fonts.BodyBold,
				})
			)
			local openMap = p.OpenMap
			if openMap then
				local x, z = AreaAdvice.centre(area)
				local mapId, areaId = route.map, route.area
				table.insert(
					children,
					Button(s, {
						LayoutOrder = 5,
						Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
						Variant = "secondary",
						Text = Text.get(use, "board.route.map"),
						OnClick = function()
							openMap({ map = mapId, x = x, z = z, zoom = 3, card = { kind = "area", id = areaId } })
						end,
					})
				)
			end
		end
		return panel(s, {
			LayoutOrder = 2,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
		}, children)
	end)

	local sideCard = scope:Computed(function(use, s: Scope): Instance?
		local t = use(tab)
		local lvl = use(level) or 1
		local q = use(quests)
		if type(q) ~= "table" then
			return nil
		end
		local children: { any } = {
			padding(s, 10),
			s:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = 1, Transparency = 0.2 }),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
		}
		local function line(order: number, text: string, color: Color3?, height: number?)
			table.insert(
				children,
				label(s, {
					LayoutOrder = order,
					Size = UDim2.new(1, 0, 0, height or 22),
					RichText = true,
					TextWrapped = true,
					TextTruncate = Enum.TextTruncate.None,
					Text = text,
					TextColor3 = color or Theme.Paper.Text,
				})
			)
		end
		local function action(order: number, key: string, n: number, fn: () -> ())
			table.insert(
				children,
				Button(s, {
					LayoutOrder = order,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					Variant = "primary",
					Disabled = n == 0,
					Text = Text.get(use, key, { n = n }),
					OnClick = fn,
				})
			)
		end
		if t == "hunt" then
			-- the hunting contracts' counts and the two actions at this NPC
			local state = Contracts.stateOf(q)
			local npcId = use(NpcPresence.Current) or Contracts.BOARD
			local canTake = #Contracts.acceptable(state, lvl, npcId)
			local canHand = #Contracts.ready(state, npcId)
			line(1, `<b>{Text.get(use, "contract.board.title")}</b>`, Theme.Paper.Heading, 26)
			line(
				2,
				Text.get(use, "contract.boardCounts", {
					available = #Contracts.eligible(state, lvl),
					active = #state.active,
					ready = #Contracts.complete(state),
				}),
				MUTED,
				44
			)
			action(3, "contract.acceptAll", canTake, function()
				ContractActions.acceptAll(npcId)
			end)
			action(4, "contract.turnInAll", canHand, function()
				ContractActions.turnInAll(npcId)
			end)
			local nextOne = Contracts.upcoming(state, lvl, 1)[1]
			if canTake == 0 and nextOne then
				line(5, Text.get(use, "contract.waiting", { level = nextOne.level }), MUTED, 44)
			end
			return panel(
				s,
				{ LayoutOrder = 1, Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y },
				children
			)
		end
		local weekly = t == "weekly"
		local period = q[t]
		if type(period) ~= "table" or #(period.list or {}) == 0 then
			return nil
		end
		local today = Time.dayNumber(use(now))
		local s0 = use(series)
		local n = needOf(t)
		local chest = chestReward(use, t, period)
		local day, shardsDue = chest.day, chest.shards
		local taken = period.bonus == true
		local due = Dailies.bonusDue(period, n)
		local title = if weekly
			then Text.get(use, "board.chest.week")
			else Text.get(use, "dailies.chest.day", {
				tier = Text.get(use, `dailies.tier.{Quests.Daily.tier(day)}`),
			})
		line(1, `<b>{title}</b>`, Theme.Paper.Heading, 26)
		-- 52: the item's level and count plaques leave the picture free
		table.insert(
			children,
			rewardRow(s, { LayoutOrder = 2, Size = UDim2.new(1, 0, 0, 56) }, chestGives(s, use, t, chest, 52))
		)
		local why = if taken
			then (if weekly
				then Text.get(use, "dailies.chest.takenWeek")
				else Text.get(use, "dailies.chest.tomorrow", { day = Dailies.tomorrowDay(s0, today) }))
			elseif due then Text.get(use, "board.chest.ready")
			elseif not shardsDue and lvl < Quests.Daily.SHARD_MIN_LEVEL then Text.get(
				use,
				"quest.set.shardsLevel",
				{ level = Quests.Daily.SHARD_MIN_LEVEL }
			)
			else Text.get(use, "board.chest.after", { n = n })
		line(3, why, if taken or due then GREEN else MUTED, if taken then 44 else 22)
		-- one click anywhere once the set is paid
		table.insert(
			children,
			Button(s, {
				Name = "OpenChest",
				LayoutOrder = 4,
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				Variant = "primary",
				Disabled = not due,
				Text = Text.get(use, if taken then "quest.claimedButton" else "dailies.hud.open"),
				OnClick = function()
					act(function()
						return Net.Invoke(if weekly then "WeeklyChest" else "DailyChest")
					end)
				end,
			})
		)
		if not weekly then
			-- the series' milestones: reached ones lit, the next one framed bright
			local best = math.max(s0.best, DayStreak.current(s0, today))
			local nextOne = DayStreak.nextMilestone(best, Quests.Daily.STREAK_MILESTONES)
			local row: { any } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 8),
				}),
			}
			for i, days in Quests.Daily.STREAK_MILESTONES do
				local reached = best >= days
				local isNext = days == nextOne
				table.insert(
					row,
					s:New("Frame")({
						LayoutOrder = i,
						Size = UDim2.fromOffset(62, 56),
						BackgroundTransparency = 1,
						[Children] = {
							label(s, {
								AnchorPoint = Vector2.new(0.5, 0),
								Position = UDim2.fromScale(0.5, 0),
								Size = UDim2.fromOffset(60, 30),
								BackgroundTransparency = if reached then 0 else 1,
								BackgroundColor3 = Theme.Brass.Frame,
								Text = Text.get(use, "board.milestone.days", { n = days }),
								TextXAlignment = Enum.TextXAlignment.Center,
								FontFace = Theme.Fonts.BodyBold,
								TextColor3 = if reached then Theme.Paper.Surface else Theme.Paper.Text,
								[Children] = {
									s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
									s:New("UIStroke")({
										ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
										Color = if isNext then Theme.Brass.Bright else Theme.Paper.Border,
										Thickness = if isNext then 2 else 1,
									}),
								},
							}),
							label(s, {
								Position = UDim2.fromOffset(0, 34),
								Size = UDim2.new(1, 0, 0, 20),
								Text = Text.get(use, `board.milestone.{days}`),
								TextXAlignment = Enum.TextXAlignment.Center,
								TextSize = Theme.TextSize.Caption,
								TextColor3 = MUTED,
							}),
						},
					})
				)
			end
			table.insert(
				children,
				s:New("Frame")({
					LayoutOrder = 6,
					Size = UDim2.new(1, 0, 0, 56),
					BackgroundTransparency = 1,
					[Children] = row,
				})
			)
		end
		return panel(
			s,
			{ LayoutOrder = 1, Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y },
			children
		)
	end)

	-- Body: one scrolling row, the cards' grid and the side column beside it (under it on a phone) ------------------
	local top = scope:Computed(function(use): number
		return use(layout).top
	end)
	local grid = scope:New("Frame")({
		Name = "Cards",
		LayoutOrder = 1,
		Size = scope:Computed(function(use): UDim2
			local side = use(layout).side
			return if side == 0 then UDim2.fromScale(1, 0) else UDim2.new(1, -(side + GAP), 0, 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIGridLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				CellPadding = UDim2.fromOffset(GAP, GAP),
				CellSize = scope:Computed(function(use): UDim2
					local l = use(layout)
					return UDim2.new(1 / l.columns, -GAP * (l.columns - 1) / l.columns, 0, l.card)
				end),
			}),
			cards :: any,
		},
	})
	local side = scope:New("Frame")({
		Name = "Side",
		LayoutOrder = 2,
		Size = scope:Computed(function(use): UDim2
			local side = use(layout).side
			return if side == 0 then UDim2.fromScale(1, 0) else UDim2.fromOffset(side, 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			sideCard :: any,
			routeCard :: any,
		},
	})
	local body = scope:New("ScrollingFrame")({
		Name = "Body",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(top))
		end),
		Size = scope:Computed(function(use): UDim2
			local l = use(layout)
			return UDim2.new(1, 0, 1, -l.top)
		end),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(phone) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
				end),
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingBottom = UDim.new(0, Theme.Stroke.Room),
			}),
			grid,
			side,
		},
	})

	return { tabs, status, body }
end

return QuestBoard
