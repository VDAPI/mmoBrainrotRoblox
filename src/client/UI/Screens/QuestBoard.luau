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
-- Earlier history (S98 weekly tab, S99/S134k hunting block, S159 sets, owner 2026-10-21 / 11-10 / 11-11 / 12-07 layout
-- passes): docs/SESJE.md; this file replaced that layout as a whole.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ContractActions = require(script.Parent.Parent.ContractActions)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local DayRoute = require(ReplicatedStorage.Shared.Logic.DayRoute)
local DayStreak = require(ReplicatedStorage.Shared.Logic.DayStreak)
local Device = require(script.Parent.Parent.Device)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemText = require(script.Parent.Parent.ItemText)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local NpcPresence = require(script.Parent.Parent.NpcPresence)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local QuestText = require(script.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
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
}

-- Layout: Logic/WorldLayout.questBoard (the NPC window is 1080 x 700 on PC, a touch screen gives it the whole screen).
local GAP = WorldLayout.BOARD.gap
local BUTTON_W = 120

-- A glyph per notice kind (look only).
local ICONS: { [string]: string } = {
	hunt = "⚔",
	prey = "🐾",
	elites = "☠",
	elite2 = "☠",
	boss = "👑",
	event = "⚡",
	herbs = "🌿",
	gather = "🌿",
	ore = "⛏",
	fish = "🐟",
	upgrade = "⚒",
	dismantle = "⚒",
	handin = "✉",
	duels = "⚔",
	contract = "↗",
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
	reward: string,
	info: string,
	claim: (() -> (boolean, string?))?,
	reroll: (() -> ())?,
	touch: boolean,
	compact: boolean, -- a phone's card (WorldLayout.BOARD.cardPhone)
}

local function card(s: Scope, use: Fusion.Use, c: Card): Instance
	local done = c.have >= c.need
	local ready = done and not c.claimed and c.claim ~= nil
	local buttonH = if c.touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	local button: Instance? = nil
	local claim = c.claim
	if claim and (done or c.claimed) then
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
		button = Button(s, {
			Name = "Reroll",
			AnchorPoint = Vector2.new(1, 1),
			Position = UDim2.fromScale(1, 1),
			Size = UDim2.fromOffset(BUTTON_W, buttonH),
			Variant = "ghost",
			TextSize = Theme.TextSize.Small,
			Text = `⇄ {Text.get(use, "quest.reroll")}`,
			OnClick = c.reroll,
		})
	end
	local fill = if c.need > 0 then math.clamp(c.have / c.need, 0, 1) else 0
	local pad = if c.compact then 6 else 10
	local titleH = if c.compact then 28 else 34
	local subTop = if c.compact then 28 else 36
	local barTop = if c.compact then 50 else 66
	return panel(s, {
		Name = c.id,
		LayoutOrder = c.order,
		BackgroundTransparency = if c.claimed then 0.55 else 0.2,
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
			label(s, {
				Size = UDim2.fromScale(1, 1),
				Text = c.icon,
				TextXAlignment = Enum.TextXAlignment.Center,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
		}),
		-- the goal in the title ("Wolves 12/12")
		label(s, {
			Position = UDim2.fromOffset(titleH + 10, 0),
			Size = UDim2.new(1, -(titleH + 10) - 28, 0, titleH),
			Text = c.title,
			FontFace = Theme.Fonts.Display,
			TextSize = if c.compact then Theme.TextSize.Body else Theme.TextSize.Large,
			TextColor3 = if c.claimed then MUTED else Theme.Paper.Heading,
		}),
		InfoTip.new(s, {
			Text = c.info,
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, 0, 0, titleH / 2),
		}),
		label(s, {
			Position = UDim2.fromOffset(titleH + 10, subTop),
			Size = UDim2.new(1, -(titleH + 10), 0, 20),
			Text = c.sub,
			TextColor3 = MUTED,
		}),
		s:New("Frame")({
			Position = UDim2.fromOffset(0, barTop),
			Size = UDim2.new(1, 0, 0, if c.compact then 8 else 10),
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
		label(s, {
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.new(1, -(if button then BUTTON_W + 8 else 0), 0, buttonH),
			RichText = true,
			Text = (if c.tier then `<font color="{Theme.hex(Theme.Brass.Bright)}">{dots(c.tier)}</font>  ` else "")
				.. c.reward,
		}),
		button :: any,
	})
end

local function QuestBoard(scope: Scope, props: Props?): Fusion.Child
	local p: Props = props or {}
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local dayStreak = State.Value({ "account", "dayStreak" })
	local dailiesState = State.Value({ "account", "dailies" })
	local tab = scope:Value("daily")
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

	local function setCount(use: Fusion.Use, key: string): Dailies.SetProgress
		local q = use(quests)
		local period = if type(q) == "table" then q[key] else nil
		return Dailies.progress(if type(period) == "table" then period.list else nil)
	end

	-- Tabs with their counts --------------------------------------------------------------------------------------
	local tabs = Tabs(scope, {
		Selected = tab,
		Tabs = {
			{
				id = "daily",
				label = scope:Computed(function(use): string
					local pr = setCount(use, "daily")
					return `{Text.get(use, "board.tab.today")} {pr.complete}/{pr.total}`
				end),
			},
			{
				id = "weekly",
				label = scope:Computed(function(use): string
					local pr = setCount(use, "weekly")
					return `{Text.get(use, "board.tab.week")} {pr.complete}/{pr.total}`
				end),
			},
			{
				id = "hunt",
				label = scope:Computed(function(use): string
					local ready = #Contracts.complete(Contracts.stateOf(use(quests)))
					local name = Text.get(use, "board.tab.hunt")
					return if ready > 0 then `{name} ● {ready}` else name
				end),
			},
		},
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
		for i = 1, pr.total do
			local color = if i <= pr.complete then GREEN else Theme.Paper.Rule
			pips ..= `<font color="{Theme.hex(color)}">■■</font> `
		end
		local key = if t == "weekly" then "board.set.week" else "board.set.today"
		return `{Text.get(use, key, { done = pr.complete, total = pr.total })}\n{pips}`
	end)
	local streakLine = scope:Computed(function(use): string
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
			local color = if counted
				then Theme.Brass.Bright
				elseif day == today then Theme.Paper.Heading
				else Theme.Paper.Rule
			local mark = if day == today and not counted then `[{letter}]` else letter
			boxes ..= `<font color="{Theme.hex(color)}">{mark}</font> `
		end
		local shield = Text.get(use, "board.shield", { n = DayStreak.shields(s, today) })
		return `<font color="{Theme.hex(Theme.Brass.Bright)}"><b>{head}</b></font>   {boxes}  `
			.. `<font color="{Theme.hex(MUTED)}">{shield}</font>`
	end)
	local statusRight = scope:Computed(function(use): string
		local t = use(now)
		local which = use(tab)
		if which == "weekly" then
			local days, hours = Time.split(Time.weekStart(Time.weekNumber(t) + 1) - t)
			local left = Text.get(use, "board.newInWeek", { days = days, hours = hours })
			return `{Text.get(use, "board.newIn")}\n<b>{left}</b>`
		elseif which == "hunt" then
			return Text.get(use, "board.marks", { n = Contracts.stateOf(use(quests)).marks })
		end
		local today = Time.dayNumber(t)
		return `{Text.get(use, "board.newIn")}\n<b>{Time.format((today + 1) * 86400 - t)}</b>`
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
				return if use(phone) then UDim2.new(0.6, 0, 0, 42) else UDim2.new(0, 230, 1, 0)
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
				return if use(phone) then UDim2.fromOffset(0, 44) else UDim2.fromOffset(240, 0)
			end),
			Size = scope:Computed(function(use): UDim2
				return if use(phone) then UDim2.new(1, 0, 0, 30) else UDim2.new(1, -(240 + 190), 1, 0)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				label(scope, {
					Size = UDim2.new(1, -28, 1, 0),
					RichText = true,
					Text = streakLine,
				}),
				InfoTip.new(scope, {
					Text = scope:Computed(function(use): string
						return Text.get(use, "board.streakInfo", {
							milestones = table.concat(Quests.Daily.STREAK_MILESTONES, ", "),
						})
					end),
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.fromScale(1, 0.5),
				}),
			},
		}),
		label(scope, {
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = scope:Computed(function(use): UDim2
				return if use(phone) then UDim2.new(0.4, 0, 0, 42) else UDim2.new(0, 180, 1, 0)
			end),
			RichText = true,
			TextWrapped = true,
			TextTruncate = Enum.TextTruncate.None,
			Text = statusRight,
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = MUTED,
		}),
	})

	-- Cards -----------------------------------------------------------------------------------------------------------
	local cards = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local lvl = use(level) or 1
		local touch = use(Device.Touch) == true
		local compact = use(phone)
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
			for i, entry in period.list or {} do
				local o = entry.objective
				local reward = if t == "daily"
					then Quests.Daily.reward(lvl, entry.template)
					else Quests.Weekly.reward(lvl)
				local canReroll = t == "daily" and Dailies.canReroll(period, i)
				local remote = if t == "daily" then "DailyClaim" else "WeeklyClaim"
				table.insert(
					out,
					card(s, use, {
						id = `{t}{i}`,
						order = i,
						icon = ICONS[entry.template] or "★",
						title = `{goalName(use, entry.template, o)} {math.min(entry.progress, o.n)}/{o.n}`,
						sub = goalWhere(use, entry.template, o),
						have = entry.progress,
						need = o.n,
						claimed = entry.claimed == true,
						tier = if t == "daily" then Quests.Daily.tierOf(entry.template) else nil,
						reward = Text.get(use, "board.reward", { exp = pct(reward.exp), marks = reward.marks or 0 }),
						info = rewardInfo(use, o, entry.progress, reward),
						touch = touch,
						compact = compact,
						claim = function()
							return Net.Invoke(remote, i)
						end,
						reroll = if canReroll
							then function()
								act(function()
									return Net.Invoke("DailyReroll", i)
								end, function()
									local nowId = State.Get({ "character", "quests", "daily", "list", i, "template" })
									if type(nowId) == "string" then
										Toast.push(
											Text.now("quest.reroll.ok", { title = Text.now(`daily.{nowId}.title`) }),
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
				local n = Quests.Weekly.bossContract.n
				local def = Bosses.get(boss.boss)
				local bossName = if def then Text.get(use, def.nameKey) else "?"
				local reward = Quests.Weekly.bossReward(lvl)
				table.insert(
					out,
					card(s, use, {
						id = "bossContract",
						order = 100,
						icon = ICONS.boss,
						title = `{bossName} {math.min(boss.progress, n)}/{n}`,
						sub = Text.get(use, "board.bossHunt"),
						have = boss.progress,
						need = n,
						claimed = boss.claimed == true,
						reward = Text.get(use, "board.rewardExp", { exp = pct(reward.exp) }),
						info = Text.get(use, "quest.bossContract.text", { boss = bossName, n = n })
							.. "\n"
							.. Text.get(use, "board.rewardInfo", { exp = reward.exp, gold = reward.gold, marks = 0 }),
						touch = touch,
						compact = compact,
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
					title = `{goalName(use, nil, o)} {math.min(have, o.n)}/{o.n}`,
					sub = Text.get(use, "board.contractSub", {
						n = contract.level,
						area = if area then Text.get(use, area.nameKey) else "?",
					}),
					have = have,
					need = o.n,
					claimed = false,
					reward = Text.get(use, "board.rewardMarks", { marks = contract.reward.marks or 0 }),
					info = QuestText.contractObjective(function(key: string, args: { [string]: any }?): string
						return Text.get(use, key, args)
					end, contract, have),
					touch = touch,
					compact = compact,
				})
			)
		end
		return out
	end)

	-- Side column: the chest (or the hunting counts) and today's route ------------------------------------------------
	local routeCard = scope:Computed(function(use, s: Scope): Instance
		local route = DayRoute.of(use(quests), use(level) or 1)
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
						Text = Text.get(use, "board.route.info"),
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
					Text = Text.get(use, area.nameKey),
					FontFace = Theme.Fonts.BodyBold,
				})
			)
			table.insert(
				children,
				label(s, {
					LayoutOrder = 3,
					Size = UDim2.new(1, 0, 0, 24),
					Text = Text.get(use, "board.route.goals", { n = #route.goals }),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = GREEN,
				})
			)
			local chips: { any } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					Wraps = true,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
			}
			for i, goal in route.goals do
				local word = if goal.source == "contract"
					then Text.get(use, "board.route.contract", { n = goal.index })
					else goalName(use, goal.template, goal.objective)
				table.insert(
					chips,
					s:New("TextLabel")({
						LayoutOrder = i,
						AutomaticSize = Enum.AutomaticSize.X,
						Size = UDim2.fromOffset(0, 26),
						BackgroundColor3 = Theme.Paper.Sunken,
						Text = word,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Text,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							s:New("UIPadding")({ PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }),
							s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 1, Transparency = 0.5 }),
						},
					})
				)
			end
			table.insert(
				children,
				s:New("Frame")({
					LayoutOrder = 4,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = chips,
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
		local legacy = Dailies.sanitize(use(dailiesState))
		local s0 = use(series)
		local reward = if weekly then Quests.Weekly.bonus(lvl) else Quests.Daily.bonus(lvl, DayStreak.next(s0, today))
		local shardsDue = if weekly
			then Dailies.weekShardsDue(legacy, period.week or 0, lvl)
			else Dailies.dayShardsDue(legacy, today, lvl)
		local taken = period.bonus == true
		local blessings = 0
		for _, item in (reward.items or {}) :: { { id: string, n: number } } do
			if string.sub(item.id, 1, 9) == "blessing_" then
				blessings += item.n
			end
		end
		local need = math.max(1, Exp.expToNext(lvl))
		local title = Text.get(use, if weekly then "board.chest.week" else "board.chest.day")
		line(1, `<b>{title}</b>`, Theme.Paper.Heading, 26)
		local gives = Text.get(use, "board.chest.line", {
			exp = math.floor(reward.exp / need * 100 + 0.5),
			blessings = blessings,
			marks = reward.marks or 0,
		})
		line(2, gives .. (if shardsDue then `  ·  ◆ {reward.shards or 0}` else ""), Theme.Paper.Text, 44)
		local why = if taken
			then Text.get(use, "quest.set.bonusTaken")
			elseif shardsDue then Text.get(use, "quest.set.bonusHint")
			elseif lvl < Quests.Daily.SHARD_MIN_LEVEL then Text.get(
				use,
				"quest.set.shardsLevel",
				{ level = Quests.Daily.SHARD_MIN_LEVEL }
			)
			else Text.get(use, if weekly then "quest.set.shardsTakenWeek" else "quest.set.shardsTaken")
		line(3, why, if taken then GREEN else MUTED, 44)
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
						Size = UDim2.fromOffset(62, 62),
						BackgroundTransparency = 1,
						[Children] = {
							label(s, {
								AnchorPoint = Vector2.new(0.5, 0),
								Position = UDim2.fromScale(0.5, 0),
								Size = UDim2.fromOffset(34, 34),
								BackgroundTransparency = if reached then 0 else 1,
								BackgroundColor3 = Theme.Brass.Frame,
								Text = tostring(days),
								TextXAlignment = Enum.TextXAlignment.Center,
								FontFace = Theme.Fonts.BodyBold,
								TextColor3 = if reached then Theme.Paper.Surface else Theme.Paper.Text,
								[Children] = {
									s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
									s:New("UIStroke")({
										Color = if isNext then Theme.Brass.Bright else Theme.Paper.Border,
										Thickness = if isNext then 2 else 1,
									}),
								},
							}),
							label(s, {
								Position = UDim2.fromOffset(0, 38),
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
					LayoutOrder = 4,
					Size = UDim2.new(1, 0, 0, 62),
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
			return UDim2.new(1, 0, 1, -(l.top + (if l.footer > 0 then l.footer + 6 else 0)))
		end),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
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

	-- Footer: every board takes the notices back; the Hunter's Marks
	local footer = scope:New("Frame")({
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Visible = scope:Computed(function(use): boolean
			return use(layout).footer > 0
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(layout).footer)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
			}),
			label(scope, {
				Position = UDim2.fromOffset(0, 4),
				Size = UDim2.new(0.62, 0, 1, -4),
				Text = Text.T(scope, "board.footer"),
				TextColor3 = MUTED,
			}),
			label(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 0, 0, 4),
				Size = UDim2.new(0.38, 0, 1, -4),
				TextXAlignment = Enum.TextXAlignment.Right,
				Text = scope:Computed(function(use): string
					return Text.get(use, "board.marks", { n = Contracts.stateOf(use(quests)).marks })
				end),
			}),
		},
	})

	return { tabs, status, body, footer }
end

return QuestBoard
