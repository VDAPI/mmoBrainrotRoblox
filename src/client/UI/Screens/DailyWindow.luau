--!strict
-- "Zlecenia dnia" window (powroty 2026-12-15, audit "3 z 5 + Skrzynia dnia", docs/zespol/powroty/audyt/dzienne/
-- RAPORT.md and its makieta.png). One place for the daily and weekly contracts, opened from the HUD line
-- (Hud/DailyPanel), the journal's "Zlecenia dnia" tab and the board on the plaza (QuestBoard puts it under the hunting
-- contracts and `Board` gives the second swap of the day).
--   top     the tabs Dzień / Tydzień, "Nowe za 7:42" and the (i) with the rules;
--   Dzień   the streak strip (Logic/DayStreak through Logic/Dailies.chestDay: the series, the shield, seven seals with
--           the chest's tier under days 1, 5 and 7, today lit), "Wybierz 3 z 5 · nagroda wpada od razu" with "2/3",
--           the five contracts (icon, name and where, a progress bar, the reward in one right-aligned column, "◎" to the
--           hunting ground, "⇄" while a swap is left, "✓" once paid, "Odbierz" for one the backpack had no room for);
--   Tydzień the same for the week, then the boss contract ("Wyzwanie tygodnia");
--   bottom  the chest card pinned under the list: its tier, what it gives (shards only while due on the account; a lock
--           "◆ od Lv 10" below it) and the big "Odbierz" (active once Daily.PER_DAY / Weekly.PER_WEEK are paid).
-- Every row is one fixed grid: the name column fills, the bar, the reward and the buttons have fixed widths, numbers
-- right-aligned (owner: labels left, numbers right, nothing drifts). Touch: rows 64 tall, buttons 44.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local DayStreak = require(ReplicatedStorage.Shared.Logic.DayStreak)
local Device = require(script.Parent.Parent.Device)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemText = require(script.Parent.Parent.ItemText)
local NetCall = require(script.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Tab: Fusion.Value<string>?, -- "day" | "week" (the caller may keep it between openings)
	Board: boolean?, -- opened at the board on the plaza: Daily.REROLLS_BOARD swaps
	ShowOnMap: ((target: QuestText.Target) -> ())?, -- "◎": the world map at the contract's hunting ground
}

-- The grid of a contract row (virtual pixels).
local GRID = table.freeze({
	icon = 36,
	bar = 150,
	barTouch = 110,
	reward = 190,
	button = 40,
	gap = 10,
	row = 52,
	rowTouch = 64,
	strip = 70,
	head = 30,
	chest = 84,
	chestTouch = 92,
	claim = 200,
})

-- The glyph of a contract by its objective (colour emoji or a symbol every Roblox font draws: tests/glyphs.spec).
local function glyphOf(objective: any): string
	local t = objective.type
	if t == "kill" then
		return if objective.variant == "elite" or objective.variant == "elite2" then "◆" else "⚔"
	elseif t == "boss" then
		return "👑"
	elseif t == "event" then
		return "★"
	elseif t == "gather" then
		return if objective.category == "ore" then "⚒" else "☘"
	elseif t == "fish" then
		return "≈"
	elseif t == "upgrade" or t == "dismantle" then
		return "⚒"
	elseif t == "duel" then
		return "🛡"
	end
	return "✓"
end

-- "7:42" under a day, "2d 5h" for the week
local function countdown(left: number): string
	left = math.max(0, left)
	if left >= 86400 then
		return `{left // 86400}d {(left % 86400) // 3600}h`
	end
	return string.format("%d:%02d", left // 3600, (left % 3600) // 60)
end

-- Runs a window action (NetCall reports a refusal).
local function act(name: string, ...: any)
	local args = table.pack(...)
	task.spawn(function()
		NetCall.invoke(name, table.unpack(args, 1, args.n))
	end)
end

-- "+16 570 EXP · 2 050 zł" of a reward (and its items for the tooltip).
local function rewardText(use: Fusion.Use, reward: Quests.Reward): (string, string)
	local parts: { string } = {}
	if (reward.exp or 0) > 0 then
		table.insert(parts, Text.get(use, "dailies.reward.exp", { n = Format.number(reward.exp) }))
	end
	if (reward.gold or 0) > 0 then
		table.insert(parts, Text.get(use, "dailies.reward.gold", { n = Format.number(reward.gold) }))
	end
	local tips: { string } = table.clone(parts)
	local items: { { id: string, n: number } } = reward.items or {}
	for _, item in items do
		table.insert(tips, `{item.n}× {ItemText.name(item.id)}`)
	end
	return table.concat(parts, " · "), table.concat(tips, "\n")
end

-- The chest drawn in frames: a body and a lid in the tier's colour, iron bands and a brass lock.
local function chestIcon(s: Scope, tier: string, size: number, muted: boolean): Instance
	local face = if tier == "gold" then Theme.Medal.Gold elseif tier == "iron" then Theme.Stone.Top else Theme.Wood.Light
	local band = if tier == "gold" then Theme.Wood.Dark else Theme.Stone.Edge
	return s:New("Frame")({
		Name = "Chest",
		Size = UDim2.fromOffset(size, size),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("Frame")({
				Name = "Lid",
				Position = UDim2.fromScale(0.05, 0.12),
				Size = UDim2.fromScale(0.9, 0.3),
				BackgroundColor3 = face,
				BackgroundTransparency = if muted then 0.5 else 0,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({ Color = band, Thickness = Theme.Stroke.Normal }),
				},
			}),
			s:New("Frame")({
				Name = "Body",
				Position = UDim2.fromScale(0.05, 0.42),
				Size = UDim2.fromScale(0.9, 0.46),
				BackgroundColor3 = face,
				BackgroundTransparency = if muted then 0.5 else 0,
				[Children] = {
					s:New("UIStroke")({ Color = band, Thickness = Theme.Stroke.Normal }),
					s:New("Frame")({
						Position = UDim2.fromScale(0.18, 0),
						Size = UDim2.new(0, 4, 1, 0),
						BackgroundColor3 = band,
						BorderSizePixel = 0,
					}),
					s:New("Frame")({
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(0.82, 0),
						Size = UDim2.new(0, 4, 1, 0),
						BackgroundColor3 = band,
						BorderSizePixel = 0,
					}),
				},
			}),
			s:New("Frame")({
				Name = "Lock",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.46),
				Size = UDim2.fromScale(0.2, 0.2),
				BackgroundColor3 = Theme.Brass.Bright,
				[Children] = s:New("UIStroke")({ Color = band, Thickness = Theme.Stroke.Thin }),
			}),
		},
	})
end

local function label(
	s: Scope,
	props: {
		text: string,
		size: number?,
		font: Font?,
		color: Color3?,
		align: Enum.TextXAlignment?,
		pos: UDim2?,
		dim: UDim2?,
		anchor: Vector2?,
		order: number?,
		rich: boolean?,
	}
): Instance
	return s:New("TextLabel")({
		LayoutOrder = props.order,
		AnchorPoint = props.anchor,
		Position = props.pos,
		Size = props.dim,
		BackgroundTransparency = 1,
		RichText = props.rich == true,
		Text = props.text,
		FontFace = props.font or Theme.Fonts.BodyMedium,
		TextSize = props.size or Theme.TextSize.Small,
		TextColor3 = props.color or Theme.Paper.Text,
		TextXAlignment = props.align or Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

local function DailyWindow(scope: Scope, props: Props?): Instance
	local p: Props = props or {}
	local tab: Fusion.Value<string> = p.Tab or (scope:Value("day") :: any)
	local daily = State.Value({ "character", "quests", "daily" })
	local weekly = State.Value({ "character", "quests", "weekly" })
	local level = State.Value({ "character", "level" })
	local class = State.Value({ "character", "class" })
	local frozen = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local account = State.Value({ "account", "dailies" })
	local dayStreak = State.Value({ "account", "dayStreak" })
	local touch = Device.Touch
	local compact = PhoneLayout.Compact

	local now = scope:Value(Clock.now())
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 1 then
				acc = 0
				now:set(Clock.now())
			end
		end)
	)

	-- no EXP to gain (the level cap, the Monk's freeze): the rewards show their gold (Dailies.payout)
	local noExp = scope:Computed(function(use): boolean
		local lvl = use(level) or 1
		return lvl >= Config.MaxLevel or ExpFreeze.isFrozen(use(frozen), use(frozenUntil), use(now))
	end)
	local function pay(use: Fusion.Use, reward: Quests.Reward, chest: boolean?): Quests.Reward
		return Dailies.payout(reward, use(level) or 1, use(noExp), chest)
	end

	local isWeek = scope:Computed(function(use): boolean
		return use(tab) == "week"
	end)
	local period = scope:Computed(function(use): any
		return if use(isWeek) then use(weekly) else use(daily)
	end)
	local function need(use: Fusion.Use): number
		return if use(isWeek) then Quests.Weekly.PER_WEEK else Quests.Daily.PER_DAY
	end

	-- the top line: the reset countdown and the rules
	local reset = scope:Computed(function(use): string
		local t = use(now)
		if use(isWeek) then
			return Text.get(
				use,
				"dailies.window.newIn",
				{ time = countdown(Time.weekStart(Time.weekNumber(t) + 1) - t) }
			)
		end
		return Text.get(use, "dailies.window.newIn", { time = countdown((Time.dayNumber(t) + 1) * 86400 - t) })
	end)
	local rules = scope:Computed(function(use): string
		if use(isWeek) then
			return Text.get(use, "dailies.window.rulesWeek", {
				offer = Quests.Weekly.OFFER,
				need = Quests.Weekly.PER_WEEK,
				swaps = Quests.Weekly.REROLLS,
			})
		end
		return Text.get(use, "dailies.window.rules", {
			offer = Quests.Daily.OFFER,
			need = Quests.Daily.PER_DAY,
			swaps = Quests.Daily.REROLLS,
			board = Quests.Daily.REROLLS_BOARD,
			level = Quests.Daily.SHARD_MIN_LEVEL,
		})
	end)

	-- the streak strip (Dzień only)
	local strip = scope:Computed(function(use, s: Scope): Instance?
		if use(isWeek) then
			return nil
		end
		local today = Time.dayNumber(use(now))
		local raw = use(dayStreak)
		local state = DayStreak.sanitize(raw)
		local day = Dailies.chestDay(raw, today)
		local count = DayStreak.current(raw, today) + (if state.last == today then 0 else 1)
		local d = use(daily)
		local taken = type(d) == "table" and d.bonus == true
		local seals: { Instance } = {}
		local seal = if use(touch) then 44 else 40
		for i = 1, 7 do
			local past = i < day or (i == day and taken)
			local current = i == day
			local tier = Quests.Daily.tier(i)
			local under = if current
				then Text.get(use, "dailies.streak.today", { tier = Text.get(use, `dailies.tier.short.{tier}`) })
				elseif i == 1 or i == 5 or i == 7 then Text.get(use, `dailies.tier.short.{tier}`)
				else ""
			table.insert(
				seals,
				s:New("Frame")({
					Name = `Seal{i}`,
					LayoutOrder = i,
					Size = UDim2.new(1 / 7, -4, 1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("TextLabel")({
							AnchorPoint = Vector2.new(0.5, 0),
							Position = UDim2.fromScale(0.5, 0),
							Size = UDim2.fromOffset(seal, seal),
							BackgroundColor3 = if past
								then Theme.Paper.Heading
								elseif current then Theme.Paper.Accent
								else Theme.Paper.Sunken,
							BackgroundTransparency = if past or current then 0.15 else 0.3,
							Text = if past then "✓" else tostring(i),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = if past or current then Theme.Paper.AccentText else Theme.Paper.TextMuted,
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
								s:New("UIStroke")({
									Color = if current then Theme.Brass.Bright else Theme.Paper.Border,
									Thickness = if current then Theme.Stroke.Thick else Theme.Stroke.Thin,
								}),
							},
						}),
						label(s, {
							text = under,
							size = Theme.TextSize.Caption,
							font = if current then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
							color = if current then Theme.Paper.Heading else Theme.Paper.TextMuted,
							align = Enum.TextXAlignment.Center,
							pos = UDim2.fromOffset(0, seal + 2),
							dim = UDim2.new(1, 0, 0, 18),
						}),
					},
				})
			)
		end
		local shield = DayStreak.shieldReady(state, today)
		return s:New("Frame")({
			Name = "Streak",
			LayoutOrder = 1,
			Size = UDim2.new(1, 0, 0, GRID.strip),
			BackgroundColor3 = Theme.Paper.Sunken,
			BackgroundTransparency = 0.35,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIPadding")({
					PaddingLeft = UDim.new(0, 12),
					PaddingRight = UDim.new(0, 8),
					PaddingTop = UDim.new(0, 6),
				}),
				label(s, { text = Text.get(use, "dailies.streak.title"), dim = UDim2.fromOffset(130, 18) }),
				label(s, {
					text = Text.get(use, "dailies.streak.days", { n = count }),
					size = Theme.TextSize.Large,
					font = Theme.Fonts.BodyBold,
					color = Theme.Paper.Heading,
					pos = UDim2.fromOffset(0, 18),
					dim = UDim2.fromOffset(130, 26),
				}),
				label(s, {
					text = `🛡 {Text.get(use, "dailies.streak.shield", { n = if shield then 1 else 0 })}`,
					size = Theme.TextSize.Caption,
					color = Theme.Paper.TextMuted,
					pos = UDim2.fromOffset(0, 44),
					dim = UDim2.fromOffset(130, 18),
				}),
				s:New("Frame")({
					Position = UDim2.fromOffset(136, 0),
					Size = UDim2.new(1, -136, 1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							Padding = UDim.new(0, 4),
						}),
						seals :: any,
					},
				}),
			},
		})
	end)

	-- one contract row of the fixed grid
	local function contractRow(
		s: Scope,
		use: Fusion.Use,
		order: number,
		r: {
			title: string,
			sub: string,
			objective: any,
			have: number,
			n: number,
			paid: boolean,
			locked: boolean,
			reward: Quests.Reward,
			onMap: (() -> ())?,
			onSwap: (() -> ())?,
			onClaim: (() -> ())?,
		}
	): Instance
		local rowH = if use(touch) then GRID.rowTouch else GRID.row
		local button = if use(touch) then Theme.Size.MinTouch else GRID.button
		local narrow = use(compact)
		local done = r.have >= r.n
		local muted = r.paid or r.locked
		local barW = if use(touch) then GRID.barTouch else GRID.bar
		local rewardW = if narrow then 0 else GRID.reward
		local actionsW = 2 * button + 6
		local reward, tip = rewardText(use, r.reward)
		local right = barW + GRID.gap + (if rewardW > 0 then rewardW + GRID.gap else 0) + actionsW
		local actions: { Instance } = {}
		if r.paid then
			table.insert(
				actions,
				label(s, {
					text = "✓",
					size = Theme.TextSize.Large,
					font = Theme.Fonts.BodyBold,
					color = Theme.Paper.Success,
					align = Enum.TextXAlignment.Center,
					dim = UDim2.fromOffset(button, button),
					order = 2,
				})
			)
		elseif r.onClaim then
			table.insert(
				actions,
				Button(s, {
					LayoutOrder = 2,
					Size = UDim2.fromOffset(actionsW, button),
					Variant = "primary",
					TextSize = Theme.TextSize.Small,
					Text = Text.get(use, "quest.claim"),
					OnClick = r.onClaim,
				})
			)
		elseif not r.locked then
			if r.onSwap then
				table.insert(
					actions,
					Button(s, {
						Name = "Swap",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(button, button),
						Variant = "ghost",
						Text = "⇄",
						OnClick = r.onSwap,
					})
				)
			end
			if r.onMap then
				table.insert(
					actions,
					Button(s, {
						Name = "Map",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(button, button),
						Variant = "secondary",
						Text = "◎",
						OnClick = r.onMap,
					})
				)
			end
		end
		local frame = s:New("Frame")({
			Name = `Contract{order}`,
			LayoutOrder = 10 + order,
			Size = UDim2.new(1, 0, 0, rowH),
			BackgroundColor3 = if muted then Theme.Paper.Sunken else Theme.Paper.Raised,
			BackgroundTransparency = if muted then 0.55 else 0.25,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin, Transparency = 0.4 }),
				s:New("UIPadding")({ PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }),
				-- icon
				s:New("TextLabel")({
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.fromScale(0, 0.5),
					Size = UDim2.fromOffset(GRID.icon, GRID.icon),
					BackgroundColor3 = Theme.Paper.Sunken,
					BackgroundTransparency = 0.2,
					Text = glyphOf(r.objective),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = if muted then Theme.Paper.TextMuted else Theme.Paper.Heading,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							Color = if muted then Theme.Paper.Border else Theme.Brass.Bright,
							Thickness = Theme.Stroke.Thin,
						}),
					},
				}),
				-- the name and where (on a phone the reward takes the second line)
				label(s, {
					text = r.title,
					size = Theme.TextSize.Body,
					font = Theme.Fonts.BodyBold,
					color = if muted then Theme.Paper.TextMuted else Theme.Paper.Heading,
					pos = UDim2.new(0, GRID.icon + GRID.gap, 0.5, -22),
					dim = UDim2.new(1, -(GRID.icon + GRID.gap + right + GRID.gap), 0, 24),
				}),
				label(s, {
					text = if narrow then reward else r.sub,
					size = Theme.TextSize.Caption,
					color = Theme.Paper.TextMuted,
					pos = UDim2.new(0, GRID.icon + GRID.gap, 0.5, 2),
					dim = UDim2.new(1, -(GRID.icon + GRID.gap + right + GRID.gap), 0, 18),
				}),
				-- the bar with "6/9" (or ✓) on it
				s:New("Frame")({
					Name = "Bar",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -(right - barW), 0.5, 0),
					Size = UDim2.fromOffset(barW, 18),
					BackgroundColor3 = Theme.Resource.Track,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						s:New("Frame")({
							Size = UDim2.fromScale(math.clamp(r.have / math.max(1, r.n), 0, 1), 1),
							BackgroundColor3 = if done then Theme.Paper.Success else Theme.Brass.Bright,
							BackgroundTransparency = if r.locked and not done then 0.6 else 0,
							[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						}),
						label(s, {
							text = if done then "✓" else `{math.min(r.have, r.n)}/{r.n}`,
							size = Theme.TextSize.Caption,
							font = Theme.Fonts.BodyBold,
							color = Theme.Iron.Text,
							align = Enum.TextXAlignment.Center,
							dim = UDim2.fromScale(1, 1),
						}),
					},
				}),
				-- the reward, one right-aligned column
				if rewardW > 0
					then label(s, {
						text = reward,
						color = if muted then Theme.Paper.TextMuted else Theme.Paper.Text,
						align = Enum.TextXAlignment.Right,
						anchor = Vector2.new(1, 0.5),
						pos = UDim2.new(1, -(actionsW + GRID.gap), 0.5, 0),
						dim = UDim2.fromOffset(rewardW, 22),
					}) :: any
					else nil,
				-- the buttons, right-aligned in their own column
				s:New("Frame")({
					Name = "Actions",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.fromScale(1, 0.5),
					Size = UDim2.fromOffset(actionsW, button),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Right,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						actions :: any,
					},
				}),
			},
		})
		Tooltip.attach(s, frame :: GuiObject, tip)
		return frame
	end

	-- where a contract's "◎" points (nil: nothing to show on the map, e.g. the smith's tasks)
	local function targetOf(objective: any, lvl: number): QuestText.Target?
		local fake: any = { id = "daily", objectives = { objective }, turnIn = "questboard" }
		return QuestText.target(fake, { 0 }, lvl)
	end

	-- the list: "Wybierz 3 z 5", the contracts and (Tydzień) the boss contract
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local per = use(period)
		local lvl = use(level) or 1
		local week = use(isWeek)
		local n = need(use)
		local list: { any } = if type(per) == "table" and type(per.list) == "table" then per.list else {}
		local prog = Dailies.progress(list, n)
		local locked = Dailies.locked(list, n)
		local limit = if week
			then Quests.Weekly.REROLLS
			elseif p.Board then Quests.Daily.REROLLS_BOARD
			else Quests.Daily.REROLLS
		local swaps = Dailies.swapsLeft(per, limit)
		-- the heading line
		table.insert(
			out,
			s:New("Frame")({
				Name = "Head",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, GRID.head),
				BackgroundTransparency = 1,
				[Children] = {
					label(s, {
						rich = true,
						text = `<b>{Text.get(use, "dailies.window.pick", { need = n, offer = #list })}</b>  <font color="{Theme.hex(
							Theme.Paper.TextMuted
						)}">{Text.get(
							use,
							if swaps > 0 then "dailies.window.paysNowSwaps" else "dailies.window.paysNow",
							{ n = swaps }
						)}</font>`,
						size = Theme.TextSize.Body,
						color = Theme.Paper.Heading,
						dim = UDim2.new(1, -80, 1, 0),
					}),
					label(s, {
						text = if prog.all then `{prog.claimed}/{n} ✓` else `{prog.claimed}/{n}`,
						size = Theme.TextSize.Body,
						font = Theme.Fonts.BodyBold,
						color = if prog.all then Theme.Paper.Success else Theme.Paper.Heading,
						align = Enum.TextXAlignment.Right,
						anchor = Vector2.new(1, 0),
						pos = UDim2.fromScale(1, 0),
						dim = UDim2.new(0, 80, 1, 0),
					}),
				},
			})
		)
		local prefix = if week then "weekly" else "daily"
		local base = if week then Quests.Weekly.reward(lvl, use(class)) else Quests.Daily.reward(lvl)
		local reward = pay(use, base)
		for i, entry in list do
			if type(entry) == "table" and type(entry.objective) == "table" then
				local objective = entry.objective
				local have = entry.progress or 0
				local done = have >= (objective.n or 1)
				local target = if not done and p.ShowOnMap then targetOf(objective, lvl) else nil
				local full = QuestText.objective(use, objective, have)
				table.insert(
					out,
					contractRow(s, use, i, {
						title = Text.get(use, `{prefix}.{entry.template}.title`),
						sub = QuestRows.withoutCount(full, math.min(have, objective.n or 1), objective.n or 1),
						objective = objective,
						have = have,
						n = objective.n or 1,
						paid = entry.claimed == true,
						locked = locked and not entry.claimed and not done,
						reward = reward,
						onMap = if target and p.ShowOnMap
							then function()
								(p.ShowOnMap :: any)(target)
							end
							else nil,
						onSwap = if swaps > 0
								and not done
								and not locked
							then function()
								act(if week then "WeeklyReroll" else "DailyReroll", i)
							end
							else nil,
						onClaim = if done
								and not entry.claimed
								and prog.claimed < n
							then function()
								act(if week then "WeeklyClaim" else "DailyClaim", i)
							end
							else nil,
					})
				)
			end
		end
		-- Tydzień: the boss contract apart from the set
		local boss = if week and type(per) == "table" then per.boss else nil
		if type(boss) == "table" then
			local bn = Quests.Weekly.bossContract.n
			local def = Bosses.get(boss.boss)
			local name = if def then Text.get(use, def.nameKey) else "?"
			table.insert(
				out,
				contractRow(s, use, 20, {
					title = Text.get(use, "dailies.window.bossTitle"),
					sub = Text.get(use, "quest.bossContract.text.short", { boss = name, n = bn }),
					objective = { type = "boss", n = bn, boss = boss.boss },
					have = boss.progress or 0,
					n = bn,
					paid = boss.claimed == true,
					locked = false,
					reward = pay(use, Quests.Weekly.bossReward(lvl, use(class))),
					onMap = if p.ShowOnMap and (boss.progress or 0) < bn
						then function()
							local target = targetOf({ type = "boss", n = bn, boss = boss.boss }, lvl)
							if target then
								(p.ShowOnMap :: any)(target)
							else
								Toast.push(Text.now("quest.card.noMap"), "info")
							end
						end
						else nil,
					onSwap = nil,
					onClaim = if (boss.progress or 0) >= bn and not boss.claimed
						then function()
							act("BossContractClaim")
						end
						else nil,
				})
			)
		end
		return out
	end)

	-- the chest card pinned under the list
	local chestH = scope:Computed(function(use): number
		return if use(touch) then GRID.chestTouch else GRID.chest
	end)
	local chest = scope:Computed(function(use, s: Scope): Instance
		local per = use(period)
		local week = use(isWeek)
		local lvl = use(level) or 1
		local n = need(use)
		local list = if type(per) == "table" then per.list else nil
		local prog = Dailies.progress(list, n)
		local taken = type(per) == "table" and per.bonus == true
		local due = Dailies.bonusDue(per, n)
		local today = Time.dayNumber(use(now))
		local state = Dailies.sanitize(use(account))
		local tier, title, reward, shardsDue
		if week then
			tier = "gold"
			title = Text.get(use, "dailies.chest.week")
			reward = pay(use, Quests.Weekly.bonus(lvl), true)
			shardsDue = Dailies.weekShardsDue(state, if type(per) == "table" then per.week or 0 else 0, lvl)
		else
			local day = Dailies.chestDay(use(dayStreak), today)
			tier = Quests.Daily.tier(day)
			title = Text.get(use, "dailies.chest.day", { tier = Text.get(use, `dailies.tier.{tier}`) })
			reward = pay(use, Quests.Daily.bonus(lvl, day, use(class)), true)
			shardsDue = Dailies.dayShardsDue(state, today, lvl)
		end
		local line, tip = rewardText(use, reward)
		local itemsText: { string } = {}
		local items: { { id: string, n: number } } = reward.items or {}
		for _, item in items do
			table.insert(itemsText, `{item.n}× {ItemText.name(item.id)}`)
		end
		local parts = { line }
		if #itemsText > 0 then
			table.insert(parts, table.concat(itemsText, " · "))
		end
		if (reward.shards or 0) > 0 then
			if shardsDue then
				table.insert(parts, `◆ {reward.shards}`)
			elseif lvl < Quests.Daily.SHARD_MIN_LEVEL then
				table.insert(
					parts,
					Text.get(use, "dailies.chest.shardsLevel", { level = Quests.Daily.SHARD_MIN_LEVEL })
				)
			end
		end
		local text = table.concat(parts, "  ·  ")
		local status = if taken
			then (if week
				then Text.get(use, "dailies.chest.takenWeek")
				else Text.get(use, "dailies.chest.tomorrow", { day = Dailies.tomorrowDay(use(dayStreak), today) }))
			else nil
		local h = use(chestH)
		local icon = h - 24
		local card = s:New("Frame")({
			Name = "ChestCard",
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.new(1, 0, 0, h),
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = if taken then 0.5 else 0.1,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					Color = if due then Theme.Brass.Bright else Theme.Paper.Border,
					Thickness = if due then Theme.Stroke.Thick else Theme.Stroke.Thin,
				}),
				s:New("UIPadding")({ PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }),
				s:New("Frame")({
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.fromScale(0, 0.5),
					Size = UDim2.fromOffset(icon, icon),
					BackgroundTransparency = 1,
					[Children] = chestIcon(s, tier, icon, taken),
				}),
				label(s, {
					text = title,
					size = Theme.TextSize.Large,
					font = Theme.Fonts.BodyBold,
					color = if taken then Theme.Paper.TextMuted else Theme.Paper.Heading,
					pos = UDim2.new(0, icon + 14, 0.5, -28),
					dim = UDim2.new(1, -(icon + 14 + GRID.claim + 52), 0, 28),
				}),
				InfoTip.new(s, {
					Text = rules,
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -(GRID.claim + 16), 0.5, -14),
				}),
				label(s, {
					text = if taken then (status or "") else text,
					color = if taken then Theme.Paper.TextMuted else Theme.Paper.Text,
					pos = UDim2.new(0, icon + 14, 0.5, 4),
					dim = UDim2.new(1, -(icon + 14 + GRID.claim + 20), 0, 22),
				}),
				Button(s, {
					Name = "Claim",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.fromScale(1, 0.5),
					Size = UDim2.fromOffset(GRID.claim, Theme.Size.ButtonHeight),
					Variant = "primary",
					Disabled = not due,
					Text = if taken
						then Text.get(use, "quest.claimedButton")
						elseif due then Text.get(use, "quest.claim")
						else `{prog.claimed}/{n}`,
					OnClick = function()
						act(if week then "WeeklyChest" else "DailyChest")
					end,
				}),
			},
		})
		Tooltip.attach(s, card :: GuiObject, tip)
		return card
	end)

	local top = Theme.Size.TabHeight + 6
	return scope:New("Frame")({
		Name = "DailyWindow",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			Tabs(scope, {
				Selected = tab,
				Tabs = {
					{ id = "day", label = Text.T(scope, "dailies.tab.day") },
					{ id = "week", label = Text.T(scope, "dailies.tab.week") },
				},
				Size = UDim2.fromOffset(280, Theme.Size.TabHeight),
			}),
			scope:New("Frame")({
				Name = "Reset",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(1, -290, 0, Theme.Size.TabHeight),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					scope:New("TextLabel")({
						LayoutOrder = 1,
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = reset,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Text,
					}),
					InfoTip.new(scope, { LayoutOrder = 2, Text = rules }),
				},
			}),
			scope:New("Frame")({
				Name = "Body",
				Position = UDim2.fromOffset(0, top),
				Size = UDim2.new(1, 0, 1, -top),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("ScrollingFrame")({
						Name = "List",
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, 0, 1, -(use(chestH) + 8))
						end),
						BackgroundTransparency = 1,
						BorderSizePixel = 0,
						CanvasSize = UDim2.new(),
						AutomaticCanvasSize = Enum.AutomaticSize.Y,
						ScrollBarThickness = 6,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 6),
							}),
							scope:New("UIPadding")({
								PaddingRight = UDim.new(0, 8),
								PaddingLeft = UDim.new(0, Theme.Stroke.Room),
								PaddingTop = UDim.new(0, Theme.Stroke.Room),
								PaddingBottom = UDim.new(0, Theme.Stroke.Room),
							}),
							strip :: any,
							rows :: any,
						},
					}),
					chest :: any,
				},
			}),
		},
	})
end

return DailyWindow
